"""Mengatur proses pengelolaan acara, jadwal, dan tiket peserta"""

from datetime import datetime  # Membaca waktu lokal komputer
import re  # Menyamakan singkatan nama ruangan

# Algoritma dapat diuji sendiri karena tidak bergantung pada GUI
from .algoritma import insertion_sort, jumlah_kuota, linear_search
# Model dan validasi digunakan untuk memeriksa data acara serta peserta
from .data_acara import Acara, buat_peserta, id_acara, npm_peserta, wajib_jadwal, jadwal_masa_depan


class LayananTicketing:
    """Mengelola objek acara dalam dictionary dengan ID acara sebagai kunci"""

    KOLOM_URUT = ("id", "nama", "kategori", "ruangan", "tanggal", "jam", "jam_selesai", "kuota", "terdaftar", "sisa")

    def __init__(self, penyimpanan, waktu_sekarang=None):
        """Menyiapkan penyimpanan, dictionary acara, dan sumber waktu"""
        self.penyimpanan = penyimpanan
        self._acara = {}
        # Sumber waktu dapat diganti saat pengujian agar hasilnya tetap konsisten
        self.waktu_sekarang = waktu_sekarang or datetime.now

    def muat(self):
        """Membaca data dari file TXT dan menghitung jumlah acara yang berhasil dimuat"""
        daftar = self.penyimpanan.muat()
        self._acara = {}
        for acara in daftar:
            self._acara[acara.id] = acara
        return len(self._acara)

    def simpan(self):
        """Menyimpan seluruh data acara ke file TXT"""
        self.penyimpanan.simpan(self._acara.values())

    def _terapkan(self, perubahan):
        """Menyimpan perubahan ke file sebelum memperbarui data di memori"""
        # Data di memori baru diganti setelah penyimpanan berhasil
        self.penyimpanan.simpan(perubahan.values())
        self._acara = perubahan

    def _simpan_acara(self, acara):
        """Memeriksa bentrok jadwal sebelum menyimpan acara baru atau hasil perubahan"""
        if acara.tanggal:
            ruang = self.kunci_ruangan(acara.ruangan)
            for lain in self._acara.values():
                ruang_lain = self.kunci_ruangan(lain.ruangan)
                if lain.id == acara.id or ruang_lain != ruang or lain.tanggal != acara.tanggal:
                    continue
                # Dua jadwal bentrok jika masing-masing dimulai sebelum jadwal lainnya selesai
                if lain.jam_selesai:
                    bentrok = acara.jam < lain.jam_selesai and lain.jam < acara.jam_selesai
                else:
                    # Data lama mungkin hanya mempunyai jam mulai
                    bentrok = acara.jam <= lain.jam < acara.jam_selesai
                if bentrok:
                    jadwal = lain.jam
                    if lain.jam_selesai:
                        jadwal += f"-{lain.jam_selesai}"
                    raise ValueError(f"Jadwal bentrok dengan {lain.nama} ({lain.id}). "
                                     f"{lain.ruangan} sudah dipakai pada {lain.tanggal} "
                                     f"pukul {jadwal}. Pilih ruangan atau jadwal lain")
        perubahan = self._acara.copy()
        perubahan[acara.id] = acara
        self._terapkan(perubahan)

    def ambil(self, kode):
        """Mengambil acara berdasarkan ID. Program menolak ID yang tidak ditemukan"""
        kode = id_acara(kode)
        acara = self._acara.get(kode)
        if acara is None:
            raise ValueError(f"Acara {kode} tidak ditemukan")
        return acara

    def status_acara(self, acara, sekarang=None):
        """Mengambil status acara berdasarkan waktu tanpa mengubah data"""
        return acara.status_pada(sekarang if sekarang is not None else self.waktu_sekarang())

    def filter_status(self, data, status="Semua", sekarang=None):
        """Menampilkan data yang sesuai dengan status yang dipilih"""
        if status == "Semua":
            return list(data)
        if status not in ("Akan Datang", "Berlangsung", "Selesai"):
            raise ValueError("Status acara tidak dikenal")
        sekarang = sekarang if sekarang is not None else self.waktu_sekarang()
        hasil = []
        for acara in data:
            if self.status_acara(acara, sekarang) == status:
                hasil.append(acara)
        return hasil

    def ringkasan_status(self, sekarang=None):
        """Menghitung jumlah acara berdasarkan status serta total peserta dari seluruh data"""
        sekarang = sekarang if sekarang is not None else self.waktu_sekarang()
        hasil = {"Total Acara": len(self._acara), "Akan Datang": 0,
                 "Berlangsung": 0, "Selesai": 0, "Jumlah Peserta": 0,
                 "Jadwal belum lengkap": 0}
        for acara in self._acara.values():
            hasil[self.status_acara(acara, sekarang)] += 1
            hasil["Jumlah Peserta"] += acara.terdaftar
        return hasil

    def _izin_ubah(self, acara, sekarang):
        """Menolak perubahan acara yang sudah dimulai. Jadwal lama yang belum lengkap masih bisa dilengkapi"""
        if self.status_acara(acara, sekarang) in ("Berlangsung", "Selesai"):
            raise ValueError("Acara yang sedang berlangsung atau selesai tidak dapat diubah")

    def _izin_tiket(self, acara):
        """Memastikan pendaftaran dan pembatalan tiket hanya dilakukan sebelum acara dimulai"""
        if self.status_acara(acara) != "Akan Datang":
            raise ValueError("Pendaftaran dan pembatalan tiket hanya dapat dilakukan sebelum acara dimulai dengan jadwal lengkap")

    def tambah_otomatis(self, nama, kategori, ruangan, kuota, tanggal=None, jam=None, jam_selesai=None):
        """Membuat ID acara dari nomor terakhir sebelum menambahkan acara baru"""
        # Gunakan nomor berikutnya agar ID lama tidak dipakai kembali
        nomor = self.penyimpanan.nomor_terakhir + 1
        if nomor > 9999:
            raise ValueError("Seluruh nomor acara telah digunakan.")
        return self.tambah(f"EVT-{nomor:04d}", nama, kategori, ruangan, kuota, tanggal=tanggal, jam=jam, jam_selesai=jam_selesai)

    @staticmethod
    def kunci_ruangan(nama):
        """Menyeragamkan huruf, spasi, dan singkatan ruangan yang dikenal untuk perbandingan"""
        nama = nama.casefold()
        nama = re.sub(r"\bgik\b", "gedung ilmu komputer", nama)
        nama = re.sub(r"\bl(?=\s*\d)", "lantai", nama)
        # Abaikan tanda pemisah saat membandingkan, bukan saat menyimpan nama
        kunci = ""
        for huruf in nama:
            if huruf.isalnum():
                kunci += huruf
        return kunci or nama.strip()

    def pilihan_ruangan(self):
        """Mengambil daftar ruangan dari data acara tanpa menampilkan ruangan yang sama berulang kali"""
        # Dictionary membantu menghindari pilihan ruangan yang sama
        pilihan = {}
        for acara in self._acara.values():
            kunci = self.kunci_ruangan(acara.ruangan)
            if kunci not in pilihan:
                pilihan[kunci] = acara.ruangan
        # Ubah nama ruangan menjadi list untuk ditampilkan pada dropdown
        return list(pilihan.values())

    def pilihan_kategori(self):
        """Menggabungkan kategori bawaan dengan kategori tambahan dari data acara"""
        pilihan = ["Seminar", "Lokakarya", "Lomba", "Diskusi", "Lainnya"]
        for acara in self._acara.values():
            if acara.kategori not in pilihan:
                pilihan.append(acara.kategori)
        return pilihan

    def tambah(self, kode, nama, kategori, ruangan, kuota, tanggal=None, jam=None, jam_selesai=None):
        """Memeriksa dan menyimpan acara baru dari data formulir"""
        wajib_jadwal(tanggal, jam, jam_selesai)
        acara = Acara(kode, nama, kategori, ruangan, kuota, tanggal=tanggal, jam=jam, jam_selesai=jam_selesai)
        if acara.id in self._acara:
            raise ValueError(f"ID {acara.id} sudah digunakan")
        jadwal_masa_depan(acara.tanggal, acara.jam, self.waktu_sekarang())
        self._simpan_acara(acara)
        return acara

    def ubah(self, kode, **perubahan):
        """Memperbarui atribut acara yang dikirim melalui **perubahan setelah diperiksa"""
        lama = self.ambil(kode)
        sekarang = self.waktu_sekarang()
        self._izin_ubah(lama, sekarang)
        data = lama.ke_dict()
        for kolom in perubahan:
            if kolom not in ("nama", "kategori", "ruangan", "tanggal", "jam", "jam_selesai", "kuota"):
                raise ValueError("Kolom perubahan acara tidak dikenal")

        data.update(perubahan)
        wajib_jadwal(data["tanggal"], data["jam"], data["jam_selesai"])
        acara = Acara(**data)
        jadwal_masa_depan(acara.tanggal, acara.jam, sekarang)
        self._simpan_acara(acara)
        return acara

    def hapus(self, kode):
        """Menghapus acara berdasarkan ID beserta data pesertanya"""
        acara = self.ambil(kode)
        if self.status_acara(acara) == "Berlangsung":
            raise ValueError("Acara yang sedang berlangsung tidak dapat dihapus")
        perubahan = self._acara.copy()
        del perubahan[acara.id]
        self._terapkan(perubahan)

    def daftar(self, kode, npm, nama, prodi):
        """Memeriksa dan menyimpan peserta pada acara yang dipilih"""
        acara = self.ambil(kode)
        self._izin_tiket(acara)
        data = acara.ke_dict()
        peserta = buat_peserta(npm, nama, prodi)
        data["peserta"].append(peserta)
        self._simpan_acara(Acara(**data))
        return peserta

    def batalkan(self, kode, npm):
        """Menghapus peserta dari acara berdasarkan NPM"""
        acara = self.ambil(kode)
        self._izin_tiket(acara)
        data = acara.ke_dict()
        npm = npm_peserta(npm)
        for peserta in data["peserta"]:
            if peserta["npm"] == npm:
                data["peserta"].remove(peserta)
                self._simpan_acara(Acara(**data))
                return
        raise ValueError("NPM belum terdaftar di acara ini")

    def cari_peserta(self, kode, kata=""):
        """Mencari peserta satu per satu berdasarkan nama atau NPM"""
        kata = kata.strip().casefold()
        hasil = []
        for orang in self.ambil(kode).peserta:
            if kata in orang["npm"] or kata in orang["nama"].casefold():
                hasil.append(orang.copy())
        return hasil

    def cari(self, kolom="nama", kata=""):
        """Mencari acara berdasarkan kolom dan kata kunci yang dipilih"""
        if kolom not in ("id", "nama", "kategori"):
            raise ValueError("Kolom pencarian tidak dikenal")

        kata = kata.strip()
        if not kata:
            return list(self._acara.values())

        if kolom == "id":
            # Langsung ambil berdasarkan kunci. Tidak perlu memeriksa semua baris
            acara = self._acara.get(kata.upper())
            if acara is None:
                return []
            return [acara]

        return linear_search(self._acara.values(), kata.casefold(), kolom)

    def urutkan(self, data, *, kolom, menurun=False):
        """Mengurutkan data acara berdasarkan kolom dan arah yang dipilih"""
        if kolom not in self.KOLOM_URUT:
            raise ValueError("Kolom pengurutan tidak dikenal")

        if kolom in ("kuota", "terdaftar", "sisa"):
            return insertion_sort(data, kunci=lambda acara: getattr(acara, kolom),
                                  menurun=menurun)

        return insertion_sort(data, kunci=lambda acara: getattr(acara, kolom).casefold(),
                              menurun=menurun)

    def ringkasan(self, data):
        """Menghitung total kuota, peserta, dan sisa kuota dari data yang sedang ditampilkan"""
        daftar_kuota = []
        daftar_peserta = []
        for acara in data:
            daftar_kuota.append(acara.kuota)
            daftar_peserta.append(acara.terdaftar)

        # Tanda * meneruskan isi list sebagai beberapa argumen ke fungsi jumlah_kuota
        kuota = jumlah_kuota(*daftar_kuota)
        peserta = jumlah_kuota(*daftar_peserta)
        return kuota, peserta, kuota - peserta
