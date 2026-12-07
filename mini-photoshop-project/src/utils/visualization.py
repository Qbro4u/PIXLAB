"""
visualization.py
Modul ini berisi fungsi bantuan untuk mengubah matriks citra OpenCV
menjadi format yang dapat ditampilkan oleh Tkinter (PhotoImage),
serta membuat plot histogram yang rapi.
"""
import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Backend non-interaktif agar bisa dipakai di Tkinter
import matplotlib.pyplot as plt
from PIL import Image, ImageTk


def get_tk_image(image_matrix, target_size=(400, 300)):
    """
    Mengubah matriks citra OpenCV menjadi objek PhotoImage untuk ditampilkan di Tkinter.
    """
    if image_matrix is None:
        return None

    # Jika citra grayscale (2D), konversi ke RGB untuk ditampilkan
    if len(image_matrix.shape) == 2:
        display_img = cv2.cvtColor(image_matrix, cv2.COLOR_GRAY2RGB)
    else:
        display_img = cv2.cvtColor(image_matrix, cv2.COLOR_BGR2RGB)

    # Resize untuk konsistensi tampilan
    display_img = cv2.resize(display_img, target_size, interpolation=cv2.INTER_AREA)

    pil_image = Image.fromarray(display_img)
    return ImageTk.PhotoImage(image=pil_image)


def get_histogram_tk_image(image_matrix, target_size=(400, 120)): # <-- Ubah tinggi/lebar di sini
    """
    Membuat plot histogram dari citra dan mengembalikannya sebagai ImageTk.PhotoImage.
    Menggunakan style garis tebal berwarna tanpa fill, dan sumbu minimalis.
    """
    if image_matrix is None:
        return None

    # Buat figure dengan ukuran yang sesuai
    fig, ax = plt.subplots(figsize=(4.5, 1.8), dpi=100)

    # Plot Histogram
    if len(image_matrix.shape) == 2:
        # Citra grayscale
        hist = cv2.calcHist([image_matrix], [0], None, [256], [0, 256])
        ax.plot(hist, color='black', linewidth=1.5)
    else:
        # Citra berwarna (BGR) -> Urutan plot: R, G, B agar sesuai standar visual
        colors = ('r', 'g', 'b')
        # OpenCV membaca sebagai BGR, jadi index 2=Red, 1=Green, 0=Blue
        indices = (2, 1, 0) 
        
        for idx, color in zip(indices, colors):
            hist = cv2.calcHist([image_matrix], [idx], None, [256], [0, 256])
            # Menggunakan plot() bukan hist() agar tidak ada fill (area di bawah garis)
            ax.plot(hist, color=color, linewidth=1.2)

    # --- Pengaturan Tampilan Grafik (Meniru Referensi) ---
    ax.set_xlim([0, 256])
    
    # Tampilkan garis bantu tipis di sumbu Y (horizontal)
    ax.grid(axis='y', linestyle='-', linewidth=0.5, alpha=0.7, color='gray')
    
    # Sembunyikan garis bingkai (spines) atas, kanan, dan kiri
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(False)
    
    # Sumbu X: Hanya tampilkan angka di bagian bawah dengan font kecil
    ax.tick_params(axis='x', labelsize=7, bottom=True, labelbottom=True)
    
    # Sumbu Y: Sembunyikan garis tepi kiri, tapi tetap tampilkan angkanya (jika perlu)
    # Jika ingin persis seperti gambar (angka Y sangat kecil), kita bisa set ukurannya
    ax.tick_params(axis='y', labelsize=6, left=False, labelleft=True)

    # Mengatur margin agar label tidak terpotong
    fig.tight_layout(pad=0.5)

    # Render figure ke buffer
    fig.canvas.draw()
    
    # Menggunakan buffer_rgba()
    buf = np.frombuffer(fig.canvas.buffer_rgba(), dtype=np.uint8)
    buf = buf.reshape(fig.canvas.get_width_height()[::-1] + (4,))
    buf = buf[..., :3]  # Ambil hanya channel RGB, buang alpha
    plt.close(fig)

    # Resize ke ukuran target di GUI
    pil_image = Image.fromarray(buf).resize(target_size, Image.LANCZOS)
    return ImageTk.PhotoImage(image=pil_image)