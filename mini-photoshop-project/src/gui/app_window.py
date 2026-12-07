"""
app_window.py
Berisi kelas MiniPhotoshopApp yang membangun antarmuka GUI,
mengelola state aplikasi, dan memproses aksi dari pengguna.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import os
import datetime

from src.logic import image_processing as ip
from src.logic import file_handler as fh
from src.utils import visualization as vis


# =========================================================
# CUSTOM WIDGET: Input Text + Slider Kustom
# =========================================================
class CustomSliderWidget(ttk.Frame):
    """
    Widget kustom yang menggabungkan kotak input teks, deskripsi, 
    dan slider (track abu-abu + knob biru) dalam satu kesatuan.
    """
    def __init__(self, parent, param_name, description, from_, to, variable, command=None, is_float=False, float_format="{:.2f}"):
        super().__init__(parent)
        self.variable = variable
        self.command = command
        self.is_float = is_float
        self.float_format = float_format
        self.from_ = float(from_)
        self.to = float(to)

        # --- 1. Bagian Atas: Judul, Deskripsi, dan Kotak Input ---
        input_frame = ttk.Frame(self)
        input_frame.pack(fill="x", padx=8, pady=(2, 0))

        ttk.Label(input_frame, text=param_name, font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0, 0))
        ttk.Label(input_frame, text=description, font=("Helvetica", 9), foreground="#555555").pack(anchor="w", pady=(0, 3))
        
        self.entry = ttk.Entry(input_frame, font=("Helvetica", 10))
        self.entry.pack(fill="x", pady=(0, 2))
        self.entry.insert(0, self._format_value(self.variable.get()))
        
        # Bind event saat Enter ditekan atau klik di luar kotak
        self.entry.bind("<Return>", self._on_entry_change)
        self.entry.bind("<FocusOut>", self._on_entry_change)

        # --- 2. Bagian Bawah: Canvas untuk Slider ---
        self.canvas = tk.Canvas(self, height=35, background="white", highlightthickness=0, borderwidth=0)
        self.canvas.pack(fill="x", expand=True, padx=8, pady=(0, 0))

        self.track_color = "#B7B7B7"
        self.knob_color = "#0752B5"
        
        # Koordinat dan ukuran slider
        self.track_y = 20       
        self.knob_width = 14    
        self.knob_height = 14   

        # Bind event mouse untuk menggeser knob
        self.canvas.bind("<Configure>", self._redraw)
        self.canvas.bind("<Button-1>", self._on_pointer)
        self.canvas.bind("<B1-Motion>", self._on_pointer)
        self._redraw()

    def _format_value(self, value):
        """Membulatkan atau memformat nilai agar sesuai dengan tipe data (int/float)."""
        if self.is_float:
            return self.float_format.format(float(value))
        return str(int(round(float(value))))

    def _on_entry_change(self, event):
        """Dipanggil saat pengguna mengetik di kotak input dan menekan Enter."""
        try:
            val = float(self.entry.get())
            val = min(self.to, max(self.from_, val)) # Batasi nilai agar tidak keluar batas
            self.variable.set(val)
            self._redraw()
            self.entry.delete(0, tk.END)
            self.entry.insert(0, self._format_value(val))
            if self.command:
                self.command(val)
        except ValueError:
            # Jika input bukan angka, kembalikan ke nilai sebelumnya
            self.entry.delete(0, tk.END)
            self.entry.insert(0, self._format_value(self.variable.get()))

    def _value_to_x(self, value):
        """Mengonversi nilai (misal: 0-255) menjadi koordinat X di canvas."""
        width = max(self.canvas.winfo_width(), 100)
        left = self.knob_width / 2 + 4
        right = width - self.knob_width / 2 - 4
        ratio = (float(value) - self.from_) / (self.to - self.from_)
        return left + ratio * (right - left)

    def _x_to_value(self, x):
        """Mengonversi koordinat X di canvas menjadi nilai (misal: 0-255)."""
        width = max(self.canvas.winfo_width(), 100)
        left = self.knob_width / 2 + 4
        right = width - self.knob_width / 2 - 4
        ratio = (x - left) / max(right - left, 1)
        ratio = min(1.0, max(0.0, ratio))
        value = self.from_ + ratio * (self.to - self.from_)
        return round(value) if not self.is_float else value

    def _rounded_rectangle(self, x1, y1, x2, y2, radius, **kwargs):
        """Fungsi bantu untuk membuat bentuk persegi panjang dengan sudut tumpul (knob)."""
        points = [
            x1 + radius, y1, x2 - radius, y1,
            x2, y1, x2, y1 + radius,
            x2, y2 - radius, x2, y2,
            x2 - radius, y2, x1 + radius, y2,
            x1, y2, x1, y2 - radius,
            x1, y1 + radius, x1, y1
        ]
        return self.canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)

    def _redraw(self, event=None):
        """Menggambar ulang track, knob, dan angka di atas slider."""
        if not self.winfo_exists():
            return
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 100)
        left = self.knob_width / 2 + 4
        right = width - self.knob_width / 2 - 4
        x = self._value_to_x(self.variable.get())

        # Gambar garis track abu-abu
        self.canvas.create_rectangle(left, self.track_y - 2, right, self.track_y + 2, fill=self.track_color, outline=self.track_color)
        
        # Gambar angka yang mengikuti posisi knob
        self.canvas.create_text(x, 5, text=self._format_value(self.variable.get()), fill="#080808", font=("Arial", 10, "bold"))
        
        # Gambar knob biru
        self._rounded_rectangle(x - self.knob_width / 2, self.track_y - self.knob_height / 2, x + self.knob_width / 2, self.track_y + self.knob_height / 2, 4, fill=self.knob_color, outline=self.knob_color)

    def _on_pointer(self, event):
        """Dipanggil saat slider diklik atau digeser dengan mouse."""
        value = self._x_to_value(event.x)
        self.variable.set(value)
        self._redraw()
        self.entry.delete(0, tk.END)
        self.entry.insert(0, self._format_value(value))
        if self.command:
            self.command(value)

    def set_value(self, value):
        """Mengatur nilai slider secara manual dari luar kelas."""
        value = min(self.to, max(self.from_, float(value)))
        self.variable.set(value)
        self._redraw()
        self.entry.delete(0, tk.END)
        self.entry.insert(0, self._format_value(value))


# =========================================================
# KELAS UTAMA APLIKASI
# =========================================================
class MiniPhotoshopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("P I X L A B")
        self.root.geometry("1100x800")
        self.root.minsize(900, 650)

        # === State Aplikasi ===
        self.image = None               # Menyimpan matriks citra asli
        self.processed_image = None     # Menyimpan matriks citra hasil
        self.filename = None            # Menyimpan path file asli
        self.current_action = None      # Menyimpan fungsi yang akan dieksekusi
        self.current_feature_name = ""  # Menyimpan nama fitur yang aktif

        # Referensi PhotoImage untuk mencegah gambar hilang (garbage collection)
        self.tk_img_left = None
        self.tk_hist_left = None
        self.tk_img_right = None
        self.tk_hist_right = None

        # === Variabel Kontrol Tkinter ===
        self.thresh_value = tk.DoubleVar(value=128.0)
        self.brightness_value = tk.DoubleVar(value=0.0)
        self.gamma_value = tk.DoubleVar(value=1.0)
        self.mirror_key = tk.IntVar(value=1)
        self.blur_type = tk.StringVar(value="Gaussian")

        # Bangun antarmuka
        self._build_menu()
        self._build_main_layout()

    def _build_menu(self):
        """Membangun menu bar (File & Help) di bagian atas jendela."""
        menubar = tk.Menu(self.root)
        
        # Menu File
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open File", command=self.open_file)
        file_menu.add_command(label="Save File", command=self.save_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)
        
        # Menu Help
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Tentang", command=self._show_about)
        menubar.add_cascade(label="Help", menu=help_menu)
        
        self.root.config(menu=menubar)

    def _build_main_layout(self):
        """Membangun tata letak utama aplikasi (Panel Gambar, Histogram, Kontrol)."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # ---------- Frame Atas: Panel Gambar & Histogram ----------
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.BOTH, expand=True)

        # ================= PANEL KIRI (Citra Asli) =================
        left_frame = ttk.Frame(top_frame)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        
        img_frame_left = ttk.LabelFrame(left_frame, text="Original Image")
        img_frame_left.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        self.panel_img_left = ttk.Label(img_frame_left, text="[ Belum ada citra ]", anchor="center", relief=tk.SOLID, borderwidth=1)
        self.panel_img_left.pack(expand=True, anchor="center", padx=10, pady=10)

        sep_left = ttk.Separator(left_frame, orient='horizontal')
        sep_left.pack(fill='x', pady=5)

        hist_frame_left = ttk.LabelFrame(left_frame, text="Histogram")
        hist_frame_left.pack(fill=tk.X, pady=(5, 0))
        
        self.panel_hist_left = ttk.Label(hist_frame_left, relief=tk.SOLID, borderwidth=1)
        self.panel_hist_left.pack(anchor="center", padx=10, pady=10)


        # ================= PANEL KANAN (Citra Hasil) =================
        right_frame = ttk.Frame(top_frame)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        
        img_frame_right = ttk.LabelFrame(right_frame, text="Processed Image")
        img_frame_right.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        self.lbl_feature_name = ttk.Label(img_frame_right, text="(Belum ada fitur yang diproses)", font=("Helvetica", 10, "italic"))
        self.lbl_feature_name.pack(pady=(5, 0), anchor="center")

        self.panel_img_right = ttk.Label(img_frame_right, text="[ Hasil akan muncul di sini ]", anchor="center", relief=tk.SOLID, borderwidth=1)
        self.panel_img_right.pack(expand=True, anchor="center", padx=10, pady=10)

        sep_right = ttk.Separator(right_frame, orient='horizontal')
        sep_right.pack(fill='x', pady=5)

        hist_frame_right = ttk.LabelFrame(right_frame, text="Histogram")
        hist_frame_right.pack(fill=tk.X, pady=(5, 0))
        
        self.panel_hist_right = ttk.Label(hist_frame_right, relief=tk.SOLID, borderwidth=1)
        self.panel_hist_right.pack(anchor="center", padx=10, pady=10)

        top_frame.grid_columnconfigure(0, weight=1)
        top_frame.grid_columnconfigure(1, weight=1)
        top_frame.grid_rowconfigure(0, weight=1)

        # ---------- Frame Bawah: Tombol Fitur & Parameter ----------
        bottom_frame = ttk.Frame(main_frame, padding="5")
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))

        btn_frame = ttk.LabelFrame(bottom_frame, text="Fitur Pengolahan Citra")
        btn_frame.pack(side=tk.LEFT, padx=(0, 10), fill=tk.Y)

        # Daftar Tombol Fitur
        buttons = [
            ("Thresholding", self.select_thresholding),
            ("Equalization", self.select_equalization),
            ("Sketch", self.select_sketch),
            ("Blur", self.select_blur),
            ("Grayscale", self.select_grayscale),
            ("Brightness", self.select_brightness),
            ("Negative", self.select_negative),
            ("Mirroring", self.select_mirroring),
            ("Sharpening", self.select_sharpening),
            ("Edge Detection", self.select_edge_detection),
            ("Gamma Correction", self.select_gamma_correction),
            ("Contrast Stretching", self.select_contrast_stretching)
        ]

        for i, (text, cmd) in enumerate(buttons):
            btn = ttk.Button(btn_frame, text=text, command=cmd, width=18)
            btn.grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky="ew")

        # Frame Parameter
        self.param_frame = ttk.LabelFrame(bottom_frame, text="Parameters")
        self.param_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        self.param_label = ttk.Label(self.param_frame, text="Pilih fitur untuk melihat parameternya.", foreground="gray")
        self.param_label.pack(pady=20)

        # Frame Tombol Aksi (Process & Clear)
        action_frame = ttk.Frame(bottom_frame)
        action_frame.pack(side=tk.RIGHT, padx=(10, 0), fill=tk.Y)
        ttk.Button(action_frame, text="Process", command=self.process_current_action).pack(pady=2, fill=tk.X, ipadx=10, ipady=5)
        ttk.Button(action_frame, text="Clear", command=self.clear_result).pack(pady=2, fill=tk.X, ipadx=10, ipady=5)

    def _update_display(self):
        """Memperbarui semua panel (gambar & histogram) berdasarkan state saat ini."""
        # Update Panel Kiri
        if self.image is not None:
            self.tk_img_left = vis.get_tk_image(self.image)
            self.panel_img_left.configure(image=self.tk_img_left, text="")
            self.tk_hist_left = vis.get_histogram_tk_image(self.image)
            self.panel_hist_left.configure(image=self.tk_hist_left)
        else:
            self.panel_img_left.configure(image='', text="[ Belum ada citra ]")
            self.panel_hist_left.configure(image='')

        # Update Panel Kanan
        if self.processed_image is not None:
            self.tk_img_right = vis.get_tk_image(self.processed_image)
            self.panel_img_right.configure(image=self.tk_img_right, text="")
            self.tk_hist_right = vis.get_histogram_tk_image(self.processed_image)
            self.panel_hist_right.configure(image=self.tk_hist_right)
        else:
            self.panel_img_right.configure(image='', text="[ Hasil akan muncul di sini ]")
            self.panel_hist_right.configure(image='')

    def open_file(self):
        """Membuka dialog untuk memilih dan memuat file citra."""
        filepath = fh.open_image_file()
        if filepath:
            self.filename = filepath
            self.image = fh.load_image(filepath)
            # Reset state hasil dan parameter
            self.processed_image = None
            self.current_action = None
            self.current_feature_name = ""
            self.lbl_feature_name.config(text="(Belum ada fitur yang diproses)")
            self._clear_param_frame()
            self._show_param_message("Pilih fitur untuk melihat parameternya.")
            self._update_display()

    def save_file(self):
        """Menyimpan citra hasil pemrosesan ke direktori dengan nama ber-timestamp."""
        if self.processed_image is None:
            messagebox.showwarning("Peringatan", "Tidak ada citra hasil untuk disimpan.")
            return

        # Membuat format waktu YYYYMMDD_HHMMSS
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if self.filename:
            base = os.path.basename(self.filename)
            name, _ = os.path.splitext(base)
            default_name = f"{name}_{timestamp}.jpg"
        else:
            default_name = f"image_{timestamp}.jpg"

        fh.save_image_file(self.processed_image, default_name)

    def _show_about(self):
        """Menampilkan jendela informasi tentang aplikasi dan pembuatnya."""
        messagebox.showinfo(
            "Tentang Aplikasi",
            "Mini Photoshop\n"
            "Proyek Mata Kuliah IF4073 Pemrosesan Citra Digital\n"
            "Kelas: Pengolahan Citra IF-C\n\n"
            "Dibangun dengan Python, OpenCV, dan Tkinter.\n\n"
            "--- Anggota Kelompok ---\n"
            "1. Grahito Ardianto Purnomo (123240001)\n"
            "2. Fahri Hidayatullah (123240002)\n"
            "3. Krocasadigandra Arzaq Kubro Muhammmad (123240015)\n"
            "4. Afiq Faturrahman (123240010)\n\n"
            "--- Tentang Aplikasi ---\n"
            "Aplikasi ini adalah alat bantu pengolahan citra digital untuk "
            "memahami dan menerapkan berbagai metode dasar pengolahan citra.\n\n"
            "Kegunaan aplikasi ini antara lain:\n"
            "• Meningkatkan kualitas visual citra.\n"
            "• Menghilangkan derau atau mengaburkan citra.\n"
            "• Mengubah representasi citra.\n"
            "• Menganalisis fitur citra.\n"
            "• Melakukan transformasi geometri sederhana."
        )

    def _clear_param_frame(self):
        """Menghapus semua widget yang ada di dalam frame parameter."""
        for widget in self.param_frame.winfo_children():
            widget.destroy()

    def _show_param_message(self, message="Tidak ada parameter untuk fitur ini."):
        """Menampilkan pesan teks di dalam frame parameter jika tidak ada slider."""
        self._clear_param_frame()
        ttk.Label(self.param_frame, text=message, foreground="gray").pack(pady=20)

    # =========================================================
    # FUNGSI PEMBANGUN PARAMETER (SLIDER)
    # =========================================================

    def _build_threshold_params(self):
        """Membangun slider untuk parameter Thresholding."""
        self._clear_param_frame()
        self.thresh_slider = CustomSliderWidget(
            self.param_frame, param_name="Threshold Value", description="Masukkan nilai ambang batas (0 - 255).",
            from_=0, to=255, variable=self.thresh_value, is_float=False
        )
        self.thresh_slider.pack(fill="x", padx=5, pady=(5, 10))

    def _build_brightness_params(self):
        """Membangun slider untuk parameter Brightness."""
        self._clear_param_frame()
        self.bright_slider = CustomSliderWidget(
            self.param_frame, param_name="Brightness", description="Masukkan nilai kecerahan (-255 s/d 255).",
            from_=-255, to=255, variable=self.brightness_value, is_float=False
        )
        self.bright_slider.pack(fill="x", padx=5, pady=(5, 10))

    def _build_gamma_params(self):
        """Membangun slider untuk parameter Gamma Correction."""
        self._clear_param_frame()
        self.gamma_slider = CustomSliderWidget(
            self.param_frame, param_name="Gamma Value", description="Masukkan nilai gamma (0.1 - 5.0).",
            from_=0.1, to=5.0, variable=self.gamma_value, is_float=True, float_format="{:.2f}"
        )
        self.gamma_slider.pack(fill="x", padx=5, pady=(5, 10))

    def _build_mirror_params(self):
        """Membangun tombol radio untuk parameter Mirroring."""
        self._clear_param_frame()
        ttk.Label(self.param_frame, text="Pilih Jenis Pencerminan:").pack(anchor="w")
        ttk.Radiobutton(self.param_frame, text="Horizontal", variable=self.mirror_key, value=1).pack(anchor="w")
        ttk.Radiobutton(self.param_frame, text="Vertikal", variable=self.mirror_key, value=0).pack(anchor="w")
        ttk.Radiobutton(self.param_frame, text="Horizontal & Vertikal", variable=self.mirror_key, value=-1).pack(anchor="w")

    def _build_blur_params(self):
        """Membangun tombol radio untuk parameter Blur."""
        self._clear_param_frame()
        ttk.Label(self.param_frame, text="Pilih Jenis Blur:").pack(anchor="w")
        ttk.Radiobutton(self.param_frame, text="Gaussian Blur", variable=self.blur_type, value="Gaussian").pack(anchor="w")
        ttk.Radiobutton(self.param_frame, text="Averaging Blur", variable=self.blur_type, value="Averaging").pack(anchor="w")
        ttk.Radiobutton(self.param_frame, text="Median Blur", variable=self.blur_type, value="Median").pack(anchor="w")

    # =========================================================
    # HANDLERS FITUR (Menyiapkan aksi saat tombol diklik)
    # =========================================================

    def _check_image_loaded(self):
        """Memeriksa apakah citra sudah dimuat. Mengembalikan False jika belum."""
        if self.image is None:
            messagebox.showwarning("Peringatan", "Silakan buka file citra terlebih dahulu.")
            return False
        return True

    def select_thresholding(self):
        """Mengubah citra menjadi hitam-putih (biner) berdasarkan nilai ambang."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Thresholding"
        self._build_threshold_params()
        self.current_action = lambda: ip.apply_thresholding(self.image, int(self.thresh_value.get()))

    def select_equalization(self):
        """Meratakan histogram untuk meningkatkan kontras citra."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Equalization"
        self._show_param_message("Fitur ini tidak memerlukan parameter.")
        self.current_action = lambda: ip.apply_equalization(self.image)

    def select_sketch(self):
        """Mengubah citra menjadi efek sketsa pensil."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Sketch"
        self._show_param_message("Fitur ini tidak memerlukan parameter.")
        self.current_action = lambda: ip.apply_sketch(self.image)

    def select_blur(self):
        """Menghaluskan citra dan mengurangi derau (Gaussian, Averaging, Median)."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Blur"
        self._build_blur_params()
        def blur_action():
            t = self.blur_type.get()
            if t == "Gaussian": return ip.apply_gaussian_blur(self.image)
            elif t == "Averaging": return ip.apply_averaging_blur(self.image)
            else: return ip.apply_median_blur(self.image)
        self.current_action = blur_action

    def select_grayscale(self):
        """Mengubah citra berwarna menjadi citra derajat keabuan (hitam-putih)."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Grayscale"
        self._show_param_message("Fitur ini tidak memerlukan parameter.")
        self.current_action = lambda: ip.apply_grayscale(self.image)

    def select_brightness(self):
        """Menambah atau mengurangi tingkat kecerahan citra."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Brightness"
        self._build_brightness_params()
        self.current_action = lambda: ip.apply_brightness(self.image, int(self.brightness_value.get()))

    def select_negative(self):
        """Membalikkan warna citra (seperti film negatif)."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Negative"
        self._show_param_message("Fitur ini tidak memerlukan parameter.")
        self.current_action = lambda: ip.apply_negative(self.image)

    def select_mirroring(self):
        """Mencerminkan citra secara horizontal, vertikal, atau keduanya."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Mirroring"
        self._build_mirror_params()
        self.current_action = lambda: ip.apply_mirroring(self.image, self.mirror_key.get())

    def select_sharpening(self):
        """Menajamkan tepi objek pada citra agar terlihat lebih jelas."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Sharpening"
        self._show_param_message("Fitur ini tidak memerlukan parameter.")
        self.current_action = lambda: ip.apply_sharpening(self.image)

    def select_edge_detection(self):
        """Mendeteksi garis tepi (outline) dari objek di dalam citra."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Edge Detection"
        self._show_param_message("Fitur ini tidak memerlukan parameter.")
        self.current_action = lambda: ip.apply_edge_detection(self.image)

    def select_gamma_correction(self):
        """Menyesuaikan kecerahan menggunakan kurva non-linear (koreksi gamma)."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Gamma Correction"
        self._build_gamma_params()
        self.current_action = lambda: ip.apply_gamma_correction(self.image, self.gamma_value.get())

    def select_contrast_stretching(self):
        """Meregangkan nilai piksel untuk meningkatkan kontras secara linear."""
        if not self._check_image_loaded(): return
        self.current_feature_name = "Contrast Stretching"
        self._show_param_message("Fitur ini tidak memerlukan parameter. Nilai min/max dideteksi otomatis.")
        self.current_action = lambda: ip.apply_contrast_stretching(self.image)

    # =========================================================
    # AKSI UTAMA
    # =========================================================

    def process_current_action(self):
        """Menjalankan fungsi pemrosesan citra yang telah dipilih."""
        if not self._check_image_loaded(): return
        if self.current_action is None:
            messagebox.showinfo("Info", "Silakan pilih fitur terlebih dahulu.")
            return
        try:
            self.root.config(cursor="watch") # Mengubah kursor jadi jam pasir
            self.root.update()
            
            # Eksekusi fungsi pemrosesan
            self.processed_image = self.current_action()
            self._update_display()
            
            # Perbarui label nama fitur di panel kanan
            if self.current_feature_name:
                self.lbl_feature_name.config(text=f"Fitur: {self.current_feature_name}")
        except Exception as e:
            messagebox.showerror("Error", f"Terjadi kesalahan saat memproses citra:\n{e}")
        finally:
            self.root.config(cursor="") # Mengembalikan kursor ke normal

    def clear_result(self):
        """Menghapus citra hasil dan mereset seluruh state aplikasi."""
        self.processed_image = None
        self.current_action = None
        self.current_feature_name = ""
        self.lbl_feature_name.config(text="(Belum ada fitur yang diproses)")
        self._clear_param_frame()
        self._show_param_message("Pilih fitur untuk melihat parameternya.")
        self._update_display()