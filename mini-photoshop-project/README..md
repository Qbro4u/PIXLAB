# Mini Photoshop - Proyek Pengolahan Citra Digital

Aplikasi desktop sederhana untuk pengolahan citra digital menggunakan Python, OpenCV, dan Tkinter.

## Fitur
- Membuka dan menyimpan citra (JPEG, PNG)
- Menampilkan histogram citra asli dan hasil
- **Thresholding**: Mengubah citra menjadi biner
- **Equalization**: Perataan histogram untuk meningkatkan kontras
- **Sketch**: Efek sketsa pensil
- **Blur**: Gaussian, Averaging, dan Median Blur
- **Grayscale**: Konversi ke citra derajat keabuan
- **Brightness**: Mengatur kecerahan citra
- **Negative**: Membalikkan warna citra
- **Mirroring**: Pencerminan horizontal/vertikal
- **Sharpening**: Penajaman tepi
- **Edge Detection**: Deteksi tepi dengan operator Laplacian

## Instalasi

1.  Clone repositori ini.
2.  Buat virtual environment (disarankan):
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # Linux/Mac
    # .\.venv\Scripts\activate  # Windows