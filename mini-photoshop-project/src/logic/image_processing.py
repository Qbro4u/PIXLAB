"""
image_processing.py
Modul ini berisi semua fungsi untuk melakukan operasi pengolahan citra.
Setiap fungsi menerima matriks citra (numpy array) dan mengembalikan
matriks citra hasil pemrosesan.

CATATAN: Setiap fungsi di modul ini BERDIRI SENDIRI dan menghitung
hasilnya langsung dengan rumus matematika + operasi matriks NumPy
(konvolusi, histogram, CDF, transformasi titik, dsb.). Tidak ada
pemanggilan fungsi pengolahan citra siap pakai (OpenCV) maupun fungsi
bantu internal. Citra masukan berformat BGR (urutan channel OpenCV).
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


# =====================================================================
# OPERASI TITIK (POINT OPERATIONS)
# =====================================================================

def apply_thresholding(image, thresh_value=128):
    """
    Mengubah citra ke citra biner (hitam-putih) berdasarkan nilai ambang.

    Perhitungan:
        1. Hitung grayscale:  Y = 0.299R + 0.587G + 0.114B
        2. Untuk tiap piksel:
               s = 255   jika Y > T
               s = 0     jika Y <= T

    Args:
        image: Matriks citra masukan (BGR).
        thresh_value: Nilai ambang batas T (0-255).

    Returns:
        Citra biner (grayscale, 1 channel).
    """
    # Langkah 1: BGR -> grayscale
    if image.ndim == 2:
        gray = image.astype(np.float32)
    else:
        b = image[:, :, 0].astype(np.float32)
        g = image[:, :, 1].astype(np.float32)
        r = image[:, :, 2].astype(np.float32)
        gray = 0.299 * r + 0.587 * g + 0.114 * b
    gray = np.clip(np.rint(gray), 0, 255)

    # Langkah 2: bandingkan setiap piksel dengan ambang T
    return np.where(gray > thresh_value, 255, 0).astype(np.uint8)


def apply_grayscale(image):
    """
    Mengubah citra berwarna (BGR) menjadi citra derajat keabuan.

    Perhitungan (rata-rata berbobot sesuai sensitivitas mata):
        Gray = 0.299*R + 0.587*G + 0.114*B
    Bobot hijau paling besar karena mata manusia paling sensitif
    terhadap warna hijau.

    Args:
        image: Matriks citra masukan (BGR).

    Returns:
        Citra grayscale (1 channel).
    """
    if image.ndim == 2:      # sudah grayscale
        return image.copy()

    b = image[:, :, 0].astype(np.float32)
    g = image[:, :, 1].astype(np.float32)
    r = image[:, :, 2].astype(np.float32)

    gray = 0.299 * r + 0.587 * g + 0.114 * b

    # Bulatkan ke bilangan bulat terdekat, batasi 0-255, jadikan uint8
    return np.clip(np.rint(gray), 0, 255).astype(np.uint8)


def apply_brightness(image, value):
    """
    Menambah atau mengurangi kecerahan seluruh piksel citra.

    Perhitungan:
        s = clip(r + value, 0, 255)

    Args:
        image: Matriks citra masukan (BGR).
        value: Nilai penambahan (positif = lebih terang, negatif = lebih gelap).

    Returns:
        Citra dengan kecerahan yang telah disesuaikan.
    """
    # Gunakan int16 agar penjumlahan tidak overflow (uint8 maksimal 255)
    img_int16 = image.astype(np.int16) + int(value)
    return np.clip(img_int16, 0, 255).astype(np.uint8)


def apply_negative(image):
    """
    Membalikkan warna citra (efek negatif film).

    Perhitungan:
        s = 255 - r
    (hitam 0 menjadi putih 255, putih menjadi hitam, dst.)

    Args:
        image: Matriks citra masukan (BGR).

    Returns:
        Citra negatif.
    """
    return (255 - image.astype(np.int16)).astype(np.uint8)


def apply_gamma_correction(image, gamma=1.0):
    """
    Melakukan koreksi gamma (transformasi power-law) pada citra.

    Perhitungan:
        s = 255 * (r / 255) ^ gamma

    - gamma < 1: citra lebih terang (detail area gelap muncul).
    - gamma > 1: citra lebih gelap (detail area terang muncul).

    Karena hanya ada 256 kemungkinan nilai piksel, hasil tiap nilai
    dihitung SEKALI saja ke dalam tabel (Look-Up Table), lalu
    diterapkan ke seluruh piksel.
    """
    levels = np.arange(256, dtype=np.float32)               # r = 0..255
    mapped = 255.0 * np.power(levels / 255.0, gamma)        # s = 255*(r/255)^gamma
    lut = np.clip(np.rint(mapped), 0, 255).astype(np.uint8)
    return lut[image]


def apply_contrast_stretching(image):
    """
    Melakukan peregangan kontras (Contrast Stretching) otomatis.
    Memetakan nilai minimum-maksimum citra ke rentang penuh 0-255.

    Perhitungan:
        s = (r - r_min) * 255 / (r_max - r_min)
    """
    img_float = image.astype(np.float32)
    r_min = img_float.min()
    r_max = img_float.max()

    # Citra seragam: tidak ada yang bisa diregangkan (hindari bagi 0)
    if r_max == r_min:
        return image.copy()

    stretched = (img_float - r_min) * (255.0 / (r_max - r_min))
    return np.clip(np.rint(stretched), 0, 255).astype(np.uint8)


def apply_equalization(image):
    """
    Melakukan perataan histogram (histogram equalization) pada
    komponen luminance (Y) citra, sehingga warna tidak ikut rusak.

    Perhitungan:
        1. Pisahkan luminance:  Y = 0.299R + 0.587G + 0.114B
                                U = 0.492 * (B - Y)
                                V = 0.877 * (R - Y)
        2. Hitung histogram h(k) = jumlah piksel ber-intensitas k.
        3. Hitung CDF:  cdf(k) = h(0) + h(1) + ... + h(k)
        4. Pemetaan baru:
               s(k) = round( (cdf(k) - cdf_min) / (N - cdf_min) * 255 )
           dengan N = jumlah total piksel.
        5. Ganti Y dengan Y baru, lalu kembalikan ke BGR:
               B = Y + U / 0.492
               R = Y + V / 0.877
               G = (Y - 0.299R - 0.114B) / 0.587
    """
    is_gray = image.ndim == 2

    # --- Langkah 1: ambil kanal luminance Y (uint8) ---
    if is_gray:
        y_uint8 = image
    else:
        b = image[:, :, 0].astype(np.float32)
        g = image[:, :, 1].astype(np.float32)
        r = image[:, :, 2].astype(np.float32)
        y = 0.299 * r + 0.587 * g + 0.114 * b
        u = 0.492 * (b - y)
        v = 0.877 * (r - y)
        y_uint8 = np.clip(np.rint(y), 0, 255).astype(np.uint8)

    # --- Langkah 2: histogram ---
    total_pixels = y_uint8.size
    hist = np.bincount(y_uint8.ravel(), minlength=256)

    # --- Langkah 3: CDF ---
    cdf = np.cumsum(hist)
    cdf_min = cdf[np.nonzero(hist)[0][0]]   # CDF pada intensitas terkecil yang ada

    # Citra seragam -> tidak ada yang bisa diratakan
    if total_pixels == cdf_min:
        return image.copy()

    # --- Langkah 4: tabel pemetaan intensitas lama -> baru ---
    mapped = (cdf - cdf_min) / (total_pixels - cdf_min) * 255.0
    lut = np.clip(np.rint(mapped), 0, 255).astype(np.uint8)
    y_eq = lut[y_uint8]

    if is_gray:
        return y_eq

    # --- Langkah 5: YUV -> BGR ---
    y_eq = y_eq.astype(np.float32)
    b_new = y_eq + u / 0.492
    r_new = y_eq + v / 0.877
    g_new = (y_eq - 0.299 * r_new - 0.114 * b_new) / 0.587

    result = np.dstack((b_new, g_new, r_new))
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


# =====================================================================
# OPERASI GEOMETRIK
# =====================================================================

def apply_mirroring(image, key=1):
    """
    Mencerminkan citra dengan membalik urutan indeks piksel.

    Perhitungan (W = lebar, H = tinggi):
        Horizontal (key= 1): piksel (x, y) dipindah ke (W-1-x, y)
        Vertikal   (key= 0): piksel (x, y) dipindah ke (x, H-1-y)
        Keduanya   (key=-1): piksel (x, y) dipindah ke (W-1-x, H-1-y)

    Args:
        image: Matriks citra masukan (BGR).
        key: 1 = horizontal, 0 = vertikal, -1 = keduanya.

    Returns:
        Citra yang telah dicerminkan.
    """
    height, width = image.shape[:2]
    rows = np.arange(height)
    cols = np.arange(width)

    if key == 1 or key == -1:
        cols = (width - 1) - cols     # x' = W - 1 - x
    if key == 0 or key == -1:
        rows = (height - 1) - rows    # y' = H - 1 - y

    return image[rows[:, None], cols[None, :]]


# =====================================================================
# OPERASI FILTER SPASIAL (KONVOLUSI)
# =====================================================================
# Prinsip konvolusi yang dipakai di semua fungsi di bawah:
#   out(y, x) = sum_{i,j} kernel(i, j) * image(y + i - ph, x + j - pw)
# Daripada 4 loop bersarang per piksel (sangat lambat di Python), citra
# digeser sebanyak (tinggi_kernel x lebar_kernel) kali, dikalikan bobot
# kernel, lalu dijumlahkan. Hasilnya identik secara matematis tetapi
# jauh lebih cepat karena divektorisasi NumPy. Tepi citra diberi bingkai
# (padding) dengan memantulkan piksel tepi agar piksel pinggir punya
# tetangga.

def apply_gaussian_blur(image, kernel_size=5):
    """
    Menerapkan Gaussian Blur: rata-rata berbobot di mana piksel yang
    lebih dekat ke pusat mendapat bobot lebih besar.

    Perhitungan:
        sigma = 0.3 * ((k - 1) * 0.5 - 1) + 0.8
        g(x)  = exp(-x^2 / (2*sigma^2)),  lalu dinormalisasi sum(g) = 1
        hasil = konvolusi citra dengan g secara horizontal, lalu vertikal
                (kernel 2D Gaussian bersifat separable)
    """
    # Ukuran kernel harus ganjil agar punya piksel pusat
    k = int(kernel_size)
    if k < 1:
        k = 1
    if k % 2 == 0:
        k += 1
    p = k // 2
    height, width = image.shape[:2]

    # --- Bangun kernel Gaussian 1D ---
    sigma = 0.3 * ((k - 1) * 0.5 - 1) + 0.8
    x = np.arange(k, dtype=np.float32) - (k - 1) / 2.0
    kernel = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    kernel = kernel / kernel.sum()

    extra = [(0, 0)] * (image.ndim - 2)   # sumbu channel tidak di-pad

    # --- Konvolusi horizontal ---
    padded = np.pad(image.astype(np.float32), [(0, 0), (p, p)] + extra, mode='reflect')
    horizontal = np.zeros(image.shape, dtype=np.float32)
    for j in range(k):
        horizontal += kernel[j] * padded[:, j:j + width]

    # --- Konvolusi vertikal ---
    padded = np.pad(horizontal, [(p, p), (0, 0)] + extra, mode='reflect')
    result = np.zeros(image.shape, dtype=np.float32)
    for i in range(k):
        result += kernel[i] * padded[i:i + height, :]

    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def apply_averaging_blur(image, kernel_size=5):
    """
    Menerapkan Averaging Blur (mean filter).

    Perhitungan: setiap piksel diganti rata-rata tetangga dalam
    jendela k x k, setara dengan kernel berisi 1/(k*k):
        s(y, x) = (1 / k^2) * sum_{i,j} r(y+i, x+j)
    """
    k = int(kernel_size)
    if k < 1:
        k = 1
    if k % 2 == 0:
        k += 1
    p = k // 2
    height, width = image.shape[:2]

    extra = [(0, 0)] * (image.ndim - 2)
    padded = np.pad(image.astype(np.float32), [(p, p), (p, p)] + extra, mode='reflect')

    # Jumlahkan semua piksel dalam jendela k x k dengan menggeser citra
    total = np.zeros(image.shape, dtype=np.float32)
    for i in range(k):
        for j in range(k):
            total += padded[i:i + height, j:j + width]

    result = total / (k * k)    # bagi dengan jumlah piksel dalam jendela
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def apply_median_blur(image, kernel_size=5):
    """
    Menerapkan Median Blur. Efektif untuk noise salt-and-pepper
    karena nilai ekstrem (0 atau 255) tidak ikut menarik hasil.

    Perhitungan: untuk tiap piksel, ambil semua nilai dalam jendela
    k x k, urutkan, lalu pakai nilai tengahnya (median):
        s(y, x) = sorted(window)[(k*k) // 2]
    """
    k = int(kernel_size)
    if k < 1:
        k = 1
    if k % 2 == 0:
        k += 1
    p = k // 2
    mid = (k * k) // 2      # indeks nilai tengah setelah diurutkan

    # Jadikan (H, W, C) agar citra gray dan berwarna ditangani sama
    squeeze = image.ndim == 2
    src = image[:, :, None] if squeeze else image
    height, width, channels = src.shape

    result = np.empty_like(src)
    block = 128   # proses per blok baris agar hemat memori

    for c in range(channels):
        # Tepi diisi dengan menyalin piksel terluar
        padded = np.pad(src[:, :, c], [(p, p), (p, p)], mode='edge')
        for y0 in range(0, height, block):
            y1 = min(y0 + block, height)
            strip = padded[y0:y1 + 2 * p, :]
            # Kumpulkan semua jendela k x k -> bentuk (h, W, k*k)
            windows = sliding_window_view(strip, (k, k)).reshape(y1 - y0, width, k * k)
            # np.partition menaruh elemen ke-'mid' tepat di urutan terurutnya
            result[y0:y1, :, c] = np.partition(windows, mid, axis=-1)[..., mid]

    return result[:, :, 0] if squeeze else result


def apply_sharpening(image):
    """
    Menajamkan citra menggunakan kernel high-pass (Laplacian + citra asli).

    Kernel:
        [ 0 -1  0]
        [-1  5 -1]
        [ 0 -1  0]
    Perhitungan: s = 5*pusat - (atas + bawah + kiri + kanan)
    Ini sama dengan: citra asli + selisih terhadap tetangganya, sehingga
    tepi (perubahan intensitas tajam) diperkuat.
    """
    kernel = np.array([[0, -1, 0],
                       [-1, 5, -1],
                       [0, -1, 0]], dtype=np.float32)
    height, width = image.shape[:2]

    extra = [(0, 0)] * (image.ndim - 2)
    padded = np.pad(image.astype(np.float32), [(1, 1), (1, 1)] + extra, mode='reflect')

    result = np.zeros(image.shape, dtype=np.float32)
    for i in range(3):
        for j in range(3):
            if kernel[i, j] == 0:
                continue
            result += kernel[i, j] * padded[i:i + height, j:j + width]

    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def apply_edge_detection(image):
    """
    Mendeteksi tepi objek menggunakan operator Laplacian 3x3.

    Kernel:
        [-1 -1 -1]
        [-1  8 -1]
        [-1 -1 -1]
    Perhitungan: s = 8*pusat - (jumlah 8 tetangga)
    Area rata -> hasil 0 (hitam). Area dengan perubahan intensitas
    tajam (tepi) -> hasil besar (terang).

    Returns:
        Citra hasil deteksi tepi (grayscale).
    """
    # Langkah 1: BGR -> grayscale (dibulatkan seperti citra 8-bit)
    if image.ndim == 2:
        gray = image.astype(np.float32)
    else:
        b = image[:, :, 0].astype(np.float32)
        g = image[:, :, 1].astype(np.float32)
        r = image[:, :, 2].astype(np.float32)
        gray = np.rint(0.299 * r + 0.587 * g + 0.114 * b)

    # Langkah 2: konvolusi dengan kernel Laplacian
    kernel = np.array([[-1, -1, -1],
                       [-1,  8, -1],
                       [-1, -1, -1]], dtype=np.float32)
    height, width = gray.shape
    padded = np.pad(gray, [(1, 1), (1, 1)], mode='reflect')

    result = np.zeros(gray.shape, dtype=np.float32)
    for i in range(3):
        for j in range(3):
            result += kernel[i, j] * padded[i:i + height, j:j + width]

    # Nilai negatif dipotong menjadi 0, nilai > 255 menjadi 255
    return np.clip(np.rint(result), 0, 255).astype(np.uint8)


def apply_sketch(image):
    """
    Membuat efek sketsa pensil dengan teknik Color Dodge.

    Perhitungan:
        1. gray     = 0.299R + 0.587G + 0.114B
        2. inverted = 255 - gray
        3. blurred  = GaussianBlur(inverted, 21x21)
        4. inv_blur = 255 - blurred
        5. sketch   = min(255, gray * 256 / inv_blur)

    Di area rata, gray ~ inv_blur sehingga hasil ~ 255 (putih kertas).
    Di area tepi, gray jauh lebih kecil dari inv_blur sehingga hasil
    gelap (goresan pensil).

    Returns:
        Citra dengan efek sketsa pensil (grayscale).
    """
    # Langkah 1: grayscale
    if image.ndim == 2:
        gray = image.astype(np.float32)
    else:
        b = image[:, :, 0].astype(np.float32)
        g = image[:, :, 1].astype(np.float32)
        r = image[:, :, 2].astype(np.float32)
        gray = np.rint(0.299 * r + 0.587 * g + 0.114 * b)

    # Langkah 2: invert
    inverted = 255.0 - gray

    # Langkah 3: Gaussian blur 21x21 pada citra invert
    k = 21
    p = k // 2
    height, width = gray.shape
    sigma = 0.3 * ((k - 1) * 0.5 - 1) + 0.8
    x = np.arange(k, dtype=np.float32) - (k - 1) / 2.0
    kernel = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    kernel = kernel / kernel.sum()

    padded = np.pad(inverted, [(0, 0), (p, p)], mode='reflect')
    horizontal = np.zeros(gray.shape, dtype=np.float32)
    for j in range(k):
        horizontal += kernel[j] * padded[:, j:j + width]

    padded = np.pad(horizontal, [(p, p), (0, 0)], mode='reflect')
    blurred = np.zeros(gray.shape, dtype=np.float32)
    for i in range(k):
        blurred += kernel[i] * padded[i:i + height, :]
    blurred = np.rint(blurred)

    # Langkah 4: invert hasil blur
    inv_blur = 255.0 - blurred

    # Langkah 5: color dodge. Hindari bagi nol (bila inv_blur = 0, gray juga 0)
    denominator = np.maximum(inv_blur, 1.0)
    sketch = np.minimum(gray * 256.0 / denominator, 255.0)

    return np.clip(np.rint(sketch), 0, 255).astype(np.uint8)
