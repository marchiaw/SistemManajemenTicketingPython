"""Mengatur tampilan utama, formulir acara, dan jendela peserta menggunakan Tkinter"""

# tkinter menyediakan jendela serta variabel yang terhubung dengan widget
import tkinter as tk
# ttk membuat komponen tampilan, messagebox menampilkan pesan, dan font mengatur tulisan
from tkinter import font, messagebox, ttk


from .kalender import PilihTanggal  # Kalender untuk formulir tambah dan ubah


class IsianJam(ttk.Frame):
    """Membuat dua kotak isian untuk jam dan menit"""

    def __init__(self, induk, nilai=""):
        """Menyiapkan kotak jam dan menit dengan nilai awal dari data acara"""
        super().__init__(induk)
        aturan = (self.register(self._angka), "%P")
        self.jam = ttk.Entry(self, width=3, justify="center", validate="key",
                             validatecommand=aturan)
        self.menit = ttk.Entry(self, width=3, justify="center", validate="key",
                               validatecommand=aturan)
        self.jam.pack(side="left")
        ttk.Label(self, text=":").pack(side="left", padx=2)
        self.menit.pack(side="left")
        if nilai:
            jam, menit = nilai.split(":")
            self.jam.insert(0, jam)
            self.menit.insert(0, menit)
        self.jam.bind("<KeyRelease>", self._lanjut)

    @staticmethod
    def _angka(teks):
        """Memastikan setiap kotak hanya menerima maksimal dua digit angka"""
        return not teks or (teks.isascii() and teks.isdigit() and len(teks) <= 2)

    def _lanjut(self, event):
        """Memindahkan kursor ke kotak menit setelah dua digit jam diisi"""
        if event.keysym.removeprefix("KP_").isdigit() and len(self.jam.get()) == 2:
            self.menit.focus_set()
            self.menit.selection_range(0, "end")
            self.menit.icursor("end")

    def get(self):
        """Menggabungkan jam dan menit sebelum data diperiksa"""
        return f"{self.jam.get()}:{self.menit.get()}"


class TicketingUI:
    """Menghubungkan tampilan aplikasi dengan fungsi layanan"""

    KOLOM = {
        "id": ("ID Acara", 100),
        "nama": ("Nama Acara", 210),
        "kategori": ("Kategori", 95),
        "ruangan": ("Ruangan", 135),
        "tanggal": ("Tanggal", 100),
        "jam": ("Jam Mulai", 85),
        "jam_selesai": ("Jam Selesai", 90),
        "kuota": ("Kuota", 65),
        "terdaftar": ("Terdaftar", 85),
        "sisa": ("Sisa", 65),
        "status": ("Status Acara", 125),
    }

    def __init__(self, root, layanan):
        """Menyiapkan tampilan utama, memuat data, dan memulai pembaruan status otomatis"""
        self.root = root
        self.layanan = layanan
        self.siap = False
        self.kolom_cari = tk.StringVar(root, "Nama Acara")
        self.kata = tk.StringVar(root)
        self.kolom_urut = tk.StringVar(root, "ID Acara")
        self.arah = tk.StringVar(root, "Naik")
        self.pesan = tk.StringVar(root)
        self.statistik = tk.StringVar(root)
        self.filter_status = tk.StringVar(root, "Semua")
        self.angka_ringkasan = {nama: tk.StringVar(root, "0") for nama in
                                ("Total Acara", "Akan Datang", "Berlangsung", "Selesai", "Jumlah Peserta")}
        self.catatan_jadwal = tk.StringVar(root)
        self.rincian = tk.StringVar(root, "Pilih acara untuk melihat rincian.")
        self.kunci_cari = {"ID Acara": "id", "Nama Acara": "nama", "Kategori": "kategori"}
        self.kunci_urut = {label: kode for kode, (label, _) in self.KOLOM.items() if kode != "status"}
        self.kriteria = ("nama", "")
        self.urutan = ("id", False)
        self._bangun()
        self._muat()
        # Tkinter memanggil fungsi ini kembali setiap 60 detik
        self.root.after(60_000, self._perbarui_status)

    def _bangun(self):
        """Membuat menu, ringkasan, kolom pencarian, tabel, dan tombol aplikasi"""
        self.root.title("Ticketing FMIPA")
        lebar = min(1240, self.root.winfo_screenwidth() - 60)
        tinggi = min(780, self.root.winfo_screenheight() - 100)
        self.root.geometry(f"{max(820, lebar)}x{max(570, tinggi)}")
        self.root.minsize(820, 570)
        self.root.configure(background="#f1f4f6")
        # Warna utama untuk judul, tombol, dan tabel
        gaya = ttk.Style(self.root)
        gaya.theme_use("clam")
        keluarga = font.nametofont("TkDefaultFont", root=self.root).actual("family")
        gaya.configure(".", font=(keluarga, 10), background="#f1f4f6", foreground="#19364d")
        gaya.configure("Header.TFrame", background="#19364d")
        gaya.configure("Header.TLabel", background="#19364d", foreground="white",
                       font=(keluarga, 17, "bold"))
        gaya.configure("HeaderSub.TLabel", background="#19364d", foreground="white")
        gaya.configure("Panel.TFrame", background="white")
        gaya.configure("Panel.TLabel", background="white")
        gaya.configure("Treeview", rowheight=28, background="white", fieldbackground="white")
        gaya.configure("Treeview.Heading", background="#eaf0f4", font=(keluarga, 10, "bold"))
        gaya.map("Treeview", background=[("selected", "#d5eae6")],
                 foreground=[("selected", "#19364d")])
        gaya.configure("TButton", padding=6)
        gaya.configure("Utama.TButton", background="#20756b", foreground="white")
        gaya.map("Utama.TButton", background=[("active", "#185c54")])
        gaya.configure("Bahaya.TButton", foreground="#9e3434")
        gaya.configure("Status.TFrame", background="#e6eeef")
        gaya.configure("Status.TLabel", background="#e6eeef")

        menu = tk.Menu(self.root)
        berkas = tk.Menu(menu, tearoff=False)
        berkas.add_command(label="Simpan", command=self._simpan)
        berkas.add_command(label="Muat ulang", command=self._muat)
        berkas.add_separator()
        berkas.add_command(label="Keluar", command=self.root.destroy)
        menu.add_cascade(label="Berkas", menu=berkas)
        self.root.configure(menu=menu)

        header = ttk.Frame(self.root, style="Header.TFrame", padding=(22, 13))
        header.pack(fill="x")
        ttk.Label(header, text="Ticketing FMIPA", style="Header.TLabel").pack(side="left")
        ttk.Label(header, text="Manajemen Acara Organisasi Mahasiswa",
                  style="HeaderSub.TLabel").pack(side="right")

        isi = ttk.Frame(self.root, padding=(20, 14))
        isi.pack(fill="both", expand=True)
        isi.columnconfigure(0, weight=1)
        isi.rowconfigure(4, weight=1)

        kepala = ttk.Frame(isi)
        kepala.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.font_judul = font.nametofont("TkDefaultFont", root=self.root).copy()
        self.font_judul.configure(size=17, weight="bold")
        ttk.Label(kepala, text="Daftar Acara", font=self.font_judul).pack(side="left")
        ttk.Button(kepala, text="Tambah Acara", command=self._tambah,
                   style="Utama.TButton").pack(side="right")

        # Ringkasan menghitung seluruh data, bukan hanya hasil filter
        ringkasan = ttk.Frame(isi)
        ringkasan.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        warna = ("#19364d", "#245b92", "#20756b", "#667582", "#19364d")
        for i, (nama, nilai) in enumerate(self.angka_ringkasan.items()):
            ringkasan.columnconfigure(i, weight=1, uniform="ringkasan")
            panel = ttk.Frame(ringkasan, style="Panel.TFrame", padding=(12, 6))
            panel.grid(row=0, column=i, sticky="nsew", padx=(0, 5) if i < 4 else 0)
            ttk.Label(panel, text=nama, style="Panel.TLabel").pack(anchor="w")
            ttk.Label(panel, textvariable=nilai, style="Panel.TLabel",
                      foreground=warna[i], font=(keluarga, 16, "bold")).pack(anchor="w")
        self.label_jadwal = ttk.Label(ringkasan, textvariable=self.catatan_jadwal)
        self.label_jadwal.grid(row=1, column=0, columnspan=5, sticky="w")
        self.label_jadwal.grid_remove()

        alat = ttk.Frame(isi)
        alat.grid(row=3, column=0, sticky="ew", pady=(0, 9))
        alat.columnconfigure(2, weight=1)
        ttk.Label(alat, text="Cari menurut").grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Combobox(alat, textvariable=self.kolom_cari, values=tuple(self.kunci_cari),
                     state="readonly", width=13).grid(row=0, column=1, padx=(0, 6))
        masukan = ttk.Entry(alat, textvariable=self.kata)
        masukan.grid(row=0, column=2, sticky="ew", padx=(0, 6))
        masukan.bind("<Return>", self._cari)
        ttk.Button(alat, text="Cari", command=self._cari, style="Utama.TButton").grid(row=0, column=3, padx=(0, 6))
        ttk.Button(alat, text="Tampilkan semua", command=self._reset).grid(row=0, column=4)

        urut = ttk.Frame(isi)
        urut.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(urut, text="Urut menurut").pack(side="left", padx=(0, 6))
        ttk.Combobox(urut, textvariable=self.kolom_urut, values=tuple(self.kunci_urut),
                     state="readonly", width=13).pack(side="left", padx=(0, 6))
        ttk.Combobox(urut, textvariable=self.arah, values=("Naik", "Turun"),
                     state="readonly", width=8).pack(side="left", padx=(0, 6))
        ttk.Button(urut, text="Urutkan", command=self._urut).pack(side="left")

        pilihan_status = ttk.Combobox(urut, textvariable=self.filter_status,
                                     values=("Semua", "Akan Datang", "Berlangsung", "Selesai"),
                                     state="readonly", width=14)
        # Menempatkan pilihan di sebelah kanan dan label di sampingnya
        pilihan_status.pack(side="right")
        ttk.Label(urut, text="Status").pack(side="right", padx=(6, 6))
        pilihan_status.bind("<<ComboboxSelected>>", self._ubah_filter)

        bidang = ttk.Frame(isi)
        bidang.grid(row=4, column=0, sticky="nsew")
        self.tabel = ttk.Treeview(bidang, columns=tuple(self.KOLOM), show="headings",
                                 selectmode="browse", height=7)
        self.tabel.configure(displaycolumns=("id", "nama", "status", "kategori", "ruangan",
                                            "tanggal", "jam", "jam_selesai", "kuota", "terdaftar", "sisa"))
        for kode, (label, lebar) in self.KOLOM.items():
            self.tabel.heading(kode, text=label)
            self.tabel.column(kode, width=lebar, minwidth=55,
                              anchor="e" if kode in {"kuota", "terdaftar", "sisa"} else "w")
        self.tabel.tag_configure("Akan Datang", background="#edf4fb", foreground="#245b92")
        self.tabel.tag_configure("Berlangsung", background="#e2f2eb", foreground="#176257")
        self.tabel.tag_configure("Selesai", background="#f0f2f4", foreground="#596673")
        self.tabel.tag_configure("Jadwal belum lengkap", background="#fff4da", foreground="#79541c")
        vertikal = ttk.Scrollbar(bidang, orient="vertical", command=self.tabel.yview)
        horizontal = ttk.Scrollbar(bidang, orient="horizontal", command=self.tabel.xview)
        self.tabel.configure(yscrollcommand=vertikal.set, xscrollcommand=horizontal.set)
        self.tabel.grid(row=0, column=0, sticky="nsew")
        vertikal.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        bidang.columnconfigure(0, weight=1)
        bidang.rowconfigure(0, weight=1)

        tombol = ttk.Frame(isi)
        tombol.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self.tombol_acara = {}
        for label, aksi in (
            ("Peserta", self._peserta), ("Ubah", self._ubah), ("Hapus", self._hapus)
        ):
            widget = ttk.Button(tombol, text=label, command=aksi,
                       style="Bahaya.TButton" if label == "Hapus" else "TButton")
            widget.pack(side="left", padx=(0, 6))
            self.tombol_acara[label] = widget
        ttk.Button(tombol, text="Muat Ulang", command=self._muat).pack(side="right")
        ttk.Button(tombol, text="Simpan", command=self._simpan, style="Utama.TButton").pack(side="right", padx=6)

        rincian = ttk.LabelFrame(isi, text="Acara terpilih", padding=(9, 5))
        rincian.grid(row=6, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(rincian, textvariable=self.rincian, wraplength=745, style="Panel.TLabel").pack(anchor="w")
        self.tabel.bind("<<TreeviewSelect>>", self._tampilkan_rincian)
        self.tabel.bind("<Return>", lambda event: self._peserta())

        status = ttk.Frame(isi, style="Status.TFrame", padding=(8, 5))
        status.grid(row=7, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(status, textvariable=self.pesan, style="Status.TLabel",
                  wraplength=420).pack(side="left")
        ttk.Label(status, textvariable=self.statistik, style="Status.TLabel").pack(side="right")

    def _tampilkan_rincian(self, event=None):
        """Menampilkan rincian acara terpilih dan menyesuaikan tombol berdasarkan status"""
        pilihan = self.tabel.selection()
        if not pilihan:
            self.rincian.set("Pilih acara untuk melihat rincian.")
            for tombol in self.tombol_acara.values():
                tombol.state(["disabled"])
            return
        acara = self.layanan.ambil(pilihan[0])
        status = self.layanan.status_acara(acara)
        self.tombol_acara["Peserta"].state(["!disabled"])
        self.tombol_acara["Ubah"].state(["!disabled"])
        self.tombol_acara["Hapus"].state(["!disabled"])
        if not self.siap or status in ("Berlangsung", "Selesai"):
            self.tombol_acara["Ubah"].state(["disabled"])
        if not self.siap or status == "Berlangsung":
            self.tombol_acara["Hapus"].state(["disabled"])
        self.rincian.set(f"{acara.id}  |  {acara.nama}  |  {acara.ruangan}  |  "
                         f"{acara.terdaftar}/{acara.kuota} peserta  |  {status}")

    def _tampilkan(self):
        """Memperbarui isi tabel dan ringkasan sesuai pencarian, filter, dan pengurutan"""
        kolom, kata = self.kriteria
        kolom_urut, menurun = self.urutan
        sekarang = self.layanan.waktu_sekarang()
        hasil = self.layanan.cari(kolom, kata)
        hasil = self.layanan.filter_status(hasil, self.filter_status.get(), sekarang)
        hasil = self.layanan.urutkan(hasil, kolom=kolom_urut, menurun=menurun)
        pilihan = self.tabel.selection()
        self.tabel.delete(*self.tabel.get_children())
        for acara in hasil:
            status = self.layanan.status_acara(acara, sekarang)
            nilai = []
            for key in self.KOLOM:
                if key == "status":
                    nilai.append(status)
                else:
                    data = getattr(acara, key)
                    nilai.append("-" if data == "" else data)
            self.tabel.insert("", "end", iid=acara.id, values=nilai, tags=(status,))
        if pilihan and self.tabel.exists(pilihan[0]):
            self.tabel.selection_set(pilihan[0])
        self._tampilkan_rincian()
        kuota, peserta, sisa = self.layanan.ringkasan(hasil)
        self.statistik.set(
            f"{len(hasil)} acara tampil   ·   Kuota {kuota}   ·   Terdaftar {peserta}   ·   Sisa {sisa}"
        )

        ringkasan = self.layanan.ringkasan_status(sekarang)
        for nama, nilai in self.angka_ringkasan.items():
            nilai.set(str(ringkasan[nama]))
        belum = ringkasan["Jadwal belum lengkap"]
        self.catatan_jadwal.set(f"{belum} acara lama belum memiliki jadwal lengkap." if belum else "")
        if belum:
            self.label_jadwal.grid()
        else:
            self.label_jadwal.grid_remove()

    def _perbarui_status(self):
        """Menghitung ulang status setiap menit tanpa menulis ulang file TXT"""
        self._tampilkan()
        self.root.after(60_000, self._perbarui_status)

    def _ubah_filter(self, event=None):
        """Menampilkan acara sesuai filter status dan kata kunci yang sedang digunakan"""
        self._tampilkan()
        self.pesan.set(f"Filter status: {self.filter_status.get()}.")

    def _cari(self, event=None):
        """Mengambil kata kunci dari kolom pencarian dan menampilkan hasilnya"""
        kolom = self.kunci_cari[self.kolom_cari.get()]
        kata = self.kata.get().strip()
        self.kriteria = (kolom, kata)
        self._tampilkan()
        metode = "indeks ID (cocok persis)" if kolom == "id" else "Linear Search"
        self.pesan.set(f"Pencarian melalui {metode}." if kata else "Semua acara ditampilkan.")

    def _reset(self):
        """Menghapus kata kunci dan filter agar seluruh acara kembali ditampilkan"""
        self.kata.set("")
        self.filter_status.set("Semua")
        self._cari()

    def _urut(self):
        """Mengurutkan data menggunakan Insertion Sort sesuai pilihan pengguna"""
        self.urutan = (self.kunci_urut[self.kolom_urut.get()], self.arah.get() == "Turun")
        self._tampilkan()
        self.pesan.set(f"Insertion Sort · {self.kolom_urut.get()} · {self.arah.get().lower()}.")

    def _muat(self):
        """Membaca data TXT dan menangani kondisi file hilang atau rusak"""
        try:
            jumlah = self.layanan.muat()
            self.siap = True
            self._tampilkan()
            self.pesan.set(f"{jumlah} acara dimuat dari data proyek.")
        except FileNotFoundError:
            self.siap = False
            self._tampilkan_rincian()
            self.pesan.set("File data tidak ditemukan. Tabel dalam memori dipertahankan.")
            messagebox.showerror("Data tidak ditemukan", self.pesan.get(), parent=self.root)
        except (ValueError, OSError) as error:
            self.siap = False
            self._tampilkan_rincian()
            self.pesan.set("Muat gagal. Perbaiki atau pulihkan TXT, lalu tekan Muat Ulang.")
            messagebox.showerror("Gagal memuat", str(error), parent=self.root)

    def _aksi(self, operasi, pesan, *argumen, induk=None, **nilai):
        """Menjalankan fungsi layanan dan menampilkan pesan jika terjadi kesalahan"""
        if not self.siap:
            messagebox.showwarning("Data belum siap", "Pulihkan file lalu pilih Muat Ulang.",
                                   parent=induk or self.root)
            return False
        try:
            operasi(*argumen, **nilai)
        except (ValueError, OSError) as error:
            messagebox.showerror("Aksi gagal", str(error), parent=induk or self.root)
            return False
        self._tampilkan()
        self.pesan.set(pesan)
        return True

    def _simpan(self):
        """Menyimpan data yang sedang digunakan melalui layanan"""
        self._aksi(self.layanan.simpan, "Data tersimpan di data/acara.txt.")

    def _pilihan(self):
        """Mengambil ID acara yang dipilih atau menampilkan pengingat jika belum ada pilihan"""
        pilihan = self.tabel.selection()
        if not pilihan:
            messagebox.showinfo("Pilih acara", "Pilih satu baris pada tabel acara.",
                                parent=self.root)
            return None
        return pilihan[0]

    def _kolom_acara(self, acara=None):
        """Menyiapkan isian untuk formulir tambah dan ubah acara"""
        kolom = []
        for nama in ("nama", "kategori", "ruangan", "tanggal", "jam", "jam_selesai", "kuota"):
            label = self.KOLOM[nama][0]
            nilai = ""
            if acara is not None:
                nilai = getattr(acara, nama)
            kolom.append((nama, label, nilai))
        return kolom

    def _tambah(self):
        """Membuka formulir tambah acara"""
        self._form("Tambah acara", self._kolom_acara(), self.layanan.tambah_otomatis,
                   "Acara baru tersimpan.")

    def _ubah(self):
        """Membuka formulir ubah dengan data acara yang dipilih"""
        kode = self._pilihan()
        if kode is not None:
            acara = self.layanan.ambil(kode)
            self._form(f"Ubah {kode}", self._kolom_acara(acara), self.layanan.ubah,
                       "Perubahan acara tersimpan.", kode)

    def _hapus(self):
        """Meminta konfirmasi sebelum menghapus acara dan pesertanya"""
        kode = self._pilihan()
        if kode and messagebox.askyesno(
            "Hapus acara", f"Hapus {kode} beserta tiket pesertanya?", parent=self.root
        ):
            self._aksi(self.layanan.hapus, f"{kode} dihapus.", kode)

    def _form(self, judul, kolom, operasi, pesan, *argumen, induk=None):
        """Membuat formulir sesuai kolom yang diperlukan dan mengembalikan hasil penyimpanan"""
        tersimpan = False
        induk = induk or self.root
        dialog = tk.Toplevel(induk)
        dialog.title(judul)
        dialog.configure(background="#f1f4f6")
        kepala = ttk.Frame(dialog, style="Header.TFrame", padding=(16, 10))
        kepala.pack(fill="x")
        ttk.Label(kepala, text=judul.capitalize(), style="Header.TLabel").pack(anchor="w")
        dialog.transient(induk)
        dialog.resizable(False, False)
        isi = ttk.Frame(dialog, padding=16)
        isi.pack(fill="both", expand=True)
        isian = {}
        for baris, (key, label, nilai) in enumerate(kolom, start=1):
            ttk.Label(isi, text=label).grid(row=baris, column=0, sticky="w", padx=(0, 12))
            if key == "tanggal":
                entri = PilihTanggal(isi, nilai, tanggal_minimum=lambda: self.layanan.waktu_sekarang().date())
            elif key in ("jam", "jam_selesai"):
                entri = IsianJam(isi, nilai)
            # Kategori hanya bisa dipilih dari daftar yang tersedia
            elif key == "kategori":
                entri = ttk.Combobox(isi, width=31, state="readonly",
                                     values=self.layanan.pilihan_kategori())
                entri.set(nilai)
            elif key == "ruangan":
                # Pengguna dapat memilih ruangan lama atau mengetik ruangan baru
                entri = ttk.Combobox(isi, width=31, state="normal",
                                     values=self.layanan.pilihan_ruangan())
                entri.set(nilai)
            else:
                entri = ttk.Entry(isi, width=33)
                entri.insert(0, str(nilai))
            entri.grid(row=baris, column=1, sticky="ew", pady=5)
            isian[key] = entri

        def simpan(event=None):
            """Mengambil semua isian formulir saat tombol Simpan atau Enter ditekan"""
            nonlocal tersimpan
            nilai = {}
            for nama, entri in isian.items():
                nilai[nama] = entri.get()

            tersimpan = self._aksi(operasi, pesan, *argumen, induk=dialog, **nilai)
            if tersimpan:
                dialog.destroy()

        ttk.Button(isi, text="Batal", command=dialog.destroy).grid(
            row=len(kolom) + 1, column=0, sticky="w", pady=(10, 0))
        ttk.Button(isi, text="Simpan", command=simpan, style="Utama.TButton").grid(
            row=len(kolom) + 1, column=1, sticky="e", pady=(10, 0))
        dialog.bind("<Return>", simpan)
        dialog.wait_visibility()
        grab_sebelum = dialog.grab_current()
        dialog.grab_set()
        isian[kolom[0][0]].focus_set()
        dialog.wait_window()
        if grab_sebelum is not None and grab_sebelum.winfo_exists():
            grab_sebelum.grab_set()
        return tersimpan

    def _peserta(self):
        """Membuka jendela untuk melihat, mencari, mendaftarkan, dan membatalkan tiket peserta"""
        kode = self._pilihan()
        if kode is None:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Peserta {kode}")
        dialog.configure(background="#f1f4f6")
        kepala = ttk.Frame(dialog, style="Header.TFrame", padding=(16, 10))
        kepala.pack(fill="x")
        ttk.Label(kepala, text=f"Daftar Peserta · {kode}", style="Header.TLabel").pack(anchor="w")
        dialog.transient(self.root)
        isi = ttk.Frame(dialog, padding=16)
        isi.pack(fill="both", expand=True)
        teks = tk.StringVar(dialog)
        ttk.Label(isi, textvariable=teks).pack(anchor="w", pady=(0, 8))
        alat_cari = ttk.Frame(isi)
        alat_cari.pack(fill="x", pady=(0, 8))
        kata_peserta = tk.StringVar(dialog)
        ttk.Label(alat_cari, text="Cari NPM / nama").pack(side="left", padx=(0, 6))
        masukan = ttk.Entry(alat_cari, textvariable=kata_peserta)
        masukan.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(alat_cari, text="Cari", command=lambda: tampilkan(), style="Utama.TButton").pack(side="left", padx=(0, 6))
        ttk.Button(alat_cari, text="Tampilkan semua", command=lambda: reset_pencarian()).pack(side="left")
        masukan.bind("<Return>", lambda event: tampilkan())
        bingkai = ttk.Frame(isi)
        bingkai.pack(fill="both", expand=True)
        tabel = ttk.Treeview(bingkai, columns=("npm", "nama", "prodi"), height=7,
                             show="headings", selectmode="browse")
        for key, label, lebar in (
            ("npm", "NPM", 140), ("nama", "Nama", 195), ("prodi", "Program Studi", 175)
        ):
            tabel.heading(key, text=label)
            tabel.column(key, width=lebar)
        tabel.tag_configure("alternatif", background="#f9fafb")
        tabel.pack(side="left", fill="both", expand=True)
        gulir = ttk.Scrollbar(bingkai, orient="vertical", command=tabel.yview)
        gulir.pack(side="right", fill="y")
        tabel.configure(yscrollcommand=gulir.set)

        def tampilkan():
            """Memperbarui daftar peserta, jumlah terdaftar, dan kondisi tombol"""
            acara = self.layanan.ambil(kode)
            status = self.layanan.status_acara(acara)
            hasil = self.layanan.cari_peserta(kode, kata_peserta.get())
            teks.set(f"{acara.nama} · {acara.terdaftar}/{acara.kuota} terdaftar · {status} · {len(hasil)} tampil")
            keadaan = ["!disabled"] if self.siap and status == "Akan Datang" else ["disabled"]
            tombol_daftar.state(keadaan)
            tombol_batal.state(keadaan)
            pilihan = tabel.selection()
            tabel.delete(*tabel.get_children())
            for i, orang in enumerate(hasil):
                tabel.insert("", "end", iid=orang["npm"],
                             values=(orang["npm"], orang["nama"], orang["prodi"]),
                             tags=("alternatif",) if i % 2 else ())

            if pilihan and tabel.exists(pilihan[0]):
                tabel.selection_set(pilihan[0])

        def reset_pencarian():
            """Menghapus kata kunci pencarian peserta"""
            kata_peserta.set("")
            tampilkan()

        def perbarui_peserta():
            """Menyesuaikan kondisi tombol peserta saat waktu mulai acara tercapai"""
            nonlocal timer
            tampilkan()
            timer = dialog.after(60_000, perbarui_peserta)

        def daftar():
            """Membuka formulir pendaftaran dan memperbarui tabel setelah berhasil"""
            isian = [("npm", "NPM", ""), ("nama", "Nama", ""), ("prodi", "Program Studi", "")]
            if self._form("Daftarkan peserta", isian, self.layanan.daftar,
                          "Tiket peserta tersimpan.", kode, induk=dialog):
                tampilkan()

        def batalkan():
            """Meminta konfirmasi sebelum membatalkan tiket peserta yang dipilih"""
            pilihan = tabel.selection()
            if not pilihan:
                messagebox.showinfo("Pilih peserta", "Pilih satu baris peserta", parent=dialog)
                return
            npm = pilihan[0]
            if messagebox.askyesno("Batalkan tiket", f"Batalkan tiket NPM {npm}?", parent=dialog):
                if self._aksi(self.layanan.batalkan,
                              "Tiket dibatalkan.", kode, npm, induk=dialog):
                    tampilkan()

        tombol = ttk.Frame(isi)
        tombol.pack(fill="x", pady=(9, 0))
        tombol_daftar = ttk.Button(tombol, text="Daftarkan Peserta", command=daftar,
                                   style="Utama.TButton")
        tombol_daftar.pack(side="left", padx=(0, 6))
        tombol_batal = ttk.Button(tombol, text="Batalkan Tiket", command=batalkan, style="Bahaya.TButton")
        tombol_batal.pack(side="left")
        tombol_tutup = ttk.Button(tombol, text="Tutup")
        tombol_tutup.pack(side="right")
        tampilkan()
        # Hentikan pembaruan otomatis saat jendela peserta ditutup
        timer = dialog.after(60_000, perbarui_peserta)
        def tutup():
            """Menghentikan pembaruan otomatis sebelum jendela peserta ditutup"""
            dialog.after_cancel(timer)
            dialog.destroy()
        dialog.protocol("WM_DELETE_WINDOW", tutup)
        tombol_tutup.configure(command=tutup)
        dialog.wait_visibility()
        dialog.grab_set()
