"""
file_handler.py
Modul ini menangani operasi I/O file untuk citra: membuka dan menyimpan.
"""
import cv2
import os
from tkinter import filedialog, messagebox


def open_image_file():
    """
    Membuka dialog file dan mengembalikan path file gambar yang dipilih.
    Mengembalikan None jika pengguna membatalkan.
    """
    filetypes = (
        ('Image Files', '*.jpeg;*.jpg;*.png;*.bmp;*.tif;*.tiff'),
        ('All Files', '*.*')
    )
    filepath = filedialog.askopenfilename(
        title='Pilih Citra',
        initialdir='/',
        filetypes=filetypes
    )
    if not filepath:
        return None
    return filepath


def load_image(filepath):
    """
    Memuat citra dari path. Mengembalikan matriks citra (BGR) atau None jika gagal.
    """
    try:
        image = cv2.imread(filepath)
        if image is None:
            raise IOError("Gagal memuat citra. File mungkin rusak atau tidak didukung.")
        return image
    except Exception as e:
        messagebox.showerror("Error", f"Gagal membuka citra:\n{e}")
        return None


def save_image_file(image, default_filename="result.jpg"):
    """
    Menyimpan matriks citra ke file di folder 'output' (default).
    """
    if image is None:
        messagebox.showwarning("Peringatan", "Tidak ada citra untuk disimpan.")
        return

    # Pastikan folder output ada
    output_dir = "output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    filepath = filedialog.asksaveasfilename(
        title='Simpan Citra',
        initialdir=output_dir,
        initialfile=default_filename,
        defaultextension=".jpg",
        filetypes=(
            ('JPEG', '*.jpg'),
            ('PNG', '*.png'),
            ('Bitmap', '*.bmp'),
            ('All Files', '*.*')
        )
    )

    if not filepath:
        return

    try:
        cv2.imwrite(filepath, image)
        messagebox.showinfo("Info", f"Citra berhasil disimpan di:\n{filepath}")
    except Exception as e:
        messagebox.showerror("Error", f"Gagal menyimpan citra:\n{e}")