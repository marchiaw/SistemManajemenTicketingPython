"""Mengatur tampilan kalender untuk memilih tanggal acara"""

import calendar  # Menyusun hari dalam setiap minggu
import tkinter as tk  # Menyediakan jendela kalender
from datetime import date  # date digunakan untuk membuat dan membandingkan tanggal
from tkinter import ttk  # Tombol, label, dan daftar pilihan

BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni",
         "Juli", "Agustus", "September", "Oktober", "November", "Desember")


class PilihTanggal(ttk.Button):
    """Tombol untuk memilih dan menyimpan tanggal acara"""

    def __init__(self, induk, nilai="", tanggal_minimum=None):
        """Menyiapkan tombol dengan tanggal acara atau petunjuk pengisian"""
        self.nilai = nilai or ""
        self.tanggal_minimum = tanggal_minimum or date.today
        super().__init__(induk, text=self.nilai or "Pilih tanggal…", command=self.buka)

    def get(self):
        """Mengambil tanggal yang dipilih dalam format YYYY-MM-DD"""
        return self.nilai

    def buka(self):
        """Membuka kalender sesuai bulan acara atau bulan saat ini"""
        awal = date.fromisoformat(self.nilai) if self.nilai else self.tanggal_minimum()
        induk = self.winfo_toplevel()
        sebelumnya = induk.grab_current()
        popup = tk.Toplevel(induk)
        popup.title("Pilih tanggal acara")
        popup.transient(induk)
        popup.resizable(False, False)
        isi = ttk.Frame(popup, padding=12)
        isi.pack()
        bulan = ttk.Combobox(isi, values=BULAN, state="readonly", width=13)
        bulan.current(awal.month - 1)
        bulan.grid(row=0, column=0, sticky="w", pady=(0, 8))
        sekarang = self.tanggal_minimum().year
        pilihan = range(min(awal.year, sekarang - 10), max(awal.year, sekarang + 20) + 1)
        tahun = ttk.Combobox(isi, values=list(pilihan), state="readonly", width=7)
        tahun.set(str(awal.year))
        tahun.grid(row=0, column=1, sticky="e", pady=(0, 8))
        hari = ttk.Frame(isi)
        hari.grid(row=1, column=0, columnspan=2)

        def tutup(event=None):
            """Menutup kalender dan mengembalikan fokus ke formulir"""
            popup.destroy()
            if sebelumnya is not None:
                sebelumnya.grab_set()
            self.focus_set()

        def pilih(nomor):
            """Menyimpan tanggal berdasarkan hari, bulan, dan tahun yang dipilih"""
            tanggal = date(int(tahun.get()), bulan.current() + 1, nomor)
            if tanggal < self.tanggal_minimum():
                return
            self.nilai = tanggal.isoformat()
            self.configure(text=self.nilai)
            tutup()

        def tampilkan(event=None):
            """Menampilkan ulang susunan hari sesuai bulan dan tahun yang dipilih"""
            for widget in hari.winfo_children():
                widget.destroy()
            for kolom, nama in enumerate(("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")):
                ttk.Label(hari, text=nama).grid(row=0, column=kolom)
            pekan = calendar.monthcalendar(int(tahun.get()), bulan.current() + 1)
            for baris, minggu in enumerate(pekan, start=1):
                for kolom, nomor in enumerate(minggu):
                    if nomor:
                        tombol = ttk.Button(hari, text=str(nomor), width=4,
                                            command=lambda n=nomor: pilih(n))
                        tanggal = date(int(tahun.get()), bulan.current() + 1, nomor)
                        if tanggal < self.tanggal_minimum():
                            tombol.state(["disabled"])
                        tombol.grid(row=baris, column=kolom, padx=1, pady=1)

        bulan.bind("<<ComboboxSelected>>", tampilkan)
        tahun.bind("<<ComboboxSelected>>", tampilkan)
        popup.protocol("WM_DELETE_WINDOW", tutup)
        popup.bind("<Escape>", tutup)
        tampilkan()
        popup.wait_visibility()
        popup.grab_set()
        bulan.focus_set()
