"""
main.py
Titik masuk utama untuk aplikasi PIXLAB.
Jalankan file ini untuk memulai aplikasi: python src/main.py
"""
import tkinter as tk
import sys
import os

# Menambahkan direktori root proyek ke sys.path agar impor dari 'src' berfungsi
# ketika file dijalankan langsung dari terminal.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.gui.app_window import MiniPhotoshopApp

if __name__ == "__main__":
    root = tk.Tk()
    app = MiniPhotoshopApp(root)
    root.mainloop()