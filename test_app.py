"""Berisi pengujian fungsi aplikasi tanpa membuka tampilan GUI"""

# unittest digunakan untuk menjalankan pengujian dan memeriksa hasilnya
import unittest
from datetime import datetime  # Gunakan waktu simulasi agar hasil pengujian tidak bergantung pada tanggal komputer
# Path menentukan lokasi file pengujian
from pathlib import Path
# TemporaryDirectory memisahkan data pengujian dari file data pengguna
from tempfile import TemporaryDirectory
# patch digunakan untuk membuat simulasi kegagalan saat menyimpan file
from unittest.mock import patch

# Modul aplikasi yang diuji secara independen
from ticketing.algoritma import jumlah_kuota, insertion_sort
from ticketing.pengelolaan import LayananTicketing
from ticketing.penyimpanan import PenyimpananTXT


class TestTicketing(unittest.TestCase):
    """Menguji pengelolaan acara, pencarian, pengurutan, dan penyimpanan TXT"""

    def setUp(self):
        """Menyiapkan file sementara dan waktu simulasi sebelum setiap pengujian"""
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "acara.txt"
        self.sekarang = datetime(2026, 12, 1, 12, 0)
        self.layanan = LayananTicketing(PenyimpananTXT(self.path), lambda: self.sekarang)

    def _baca_file(self):
        """Membaca isi file untuk memastikan data tidak berubah ketika terjadi kesalahan"""
        with open(self.path, "rb") as file:
            return file.read()

    def test_bentrok_jadwal(self):
        """Menguji penolakan jadwal bentrok dan penerimaan jadwal yang tidak bentrok"""
        tambah = self.layanan.tambah_otomatis
        satu = tambah("Seminar", "Seminar", "Aula FMIPA", 10, "2026-12-05", "09:00", "10:00")
        with self.assertRaisesRegex(ValueError, "Jadwal bentrok"):
            tambah("Diskusi", "Diskusi", "aula  fmipa", 12, "2026-12-05", "09:00", "10:00")
        dua = tambah("Diskusi", "Diskusi", "Aula FMIPA", 12, "2026-12-05", "10:00", "11:00")
        with self.assertRaisesRegex(ValueError, "Jadwal bentrok"):
            self.layanan.ubah(dua.id, jam="09:00")
        self.layanan.ubah(satu.id, nama="Seminar baru")
        self.layanan.muat()
        self.assertEqual(self.layanan.ambil(dua.id).jam, "10:00")

    def test_bentrok_singkatan_ruangan(self):
        """Memastikan bentrok terdeteksi meskipun nama ruangan ditulis dengan singkatan berbeda"""
        tambah = self.layanan.tambah_otomatis
        hari = "2026-12-05"
        tambah("Seminar", "Seminar", "GIK L 1 C", 10, hari, "09:00", "11:00")
        awal = self._baca_file()
        for ruang in ("gik l1c", "GIK Lantai 1 C",
                      "Gedung Ilmu Komputer Lantai 1 C"):
            with self.subTest(ruang=ruang), self.assertRaisesRegex(ValueError, "Jadwal bentrok"):
                tambah("Diskusi", "Diskusi", ruang, 10, hari, "10:00", "12:00")
            self.assertEqual(self._baca_file(), awal)
        lain = tambah("Lomba", "Lomba", "GIK Lantai 1 B", 10, hari, "10:00", "12:00")
        with self.assertRaisesRegex(ValueError, "Jadwal bentrok"):
            self.layanan.ubah(lain.id, ruangan="Gedung Ilmu Komputer Lantai 1 C")
        self.assertEqual(self.layanan.ambil(lain.id).ruangan, "GIK Lantai 1 B")
        tambah("Diskusi", "Diskusi", "GIK Lantai 1 C", 10, hari, "11:00", "12:00")
        tambah("Diskusi", "Diskusi", "GIK Lantai 1 C", 10, "2026-12-06", "09:00", "11:00")

    def test_pilihan_ruangan(self):
        """Memastikan daftar ruangan berasal dari data acara dan tidak memiliki pilihan ganda"""
        tambah = self.layanan.tambah_otomatis
        hari = "2026-12-05"
        self.assertEqual(self.layanan.pilihan_ruangan(), [])
        tambah("Seminar", "Seminar", "GIK L 1 C", 10, hari, "09:00", "10:00")
        tambah("Diskusi", "Diskusi", "Gedung Ilmu Komputer Lantai 1 C", 10, hari, "10:00", "11:00")
        baru = tambah("Lomba", "Lomba", "Ruang Baru", 10, hari, "09:00", "10:00")
        self.assertEqual(self.layanan.pilihan_ruangan(), ["GIK L 1 C", "Ruang Baru"])
        self.layanan.muat()
        self.assertEqual(self.layanan.pilihan_ruangan(), ["GIK L 1 C", "Ruang Baru"])
        self.layanan.ubah(baru.id, ruangan="Ruang Lain")
        self.assertEqual(self.layanan.pilihan_ruangan(), ["GIK L 1 C", "Ruang Lain"])
        self.layanan.hapus(baru.id)
        self.assertEqual(self.layanan.pilihan_ruangan(), ["GIK L 1 C"])

    def test_jadwal_wajib(self):
        """Memastikan jadwal kosong atau tidak lengkap ditolak tanpa mengubah file"""
        lengkap = dict(tanggal="2026-12-05", jam="09:00", jam_selesai="10:00")
        acara = self.layanan.tambah_otomatis("Diskusi", "Diskusi", "Lab", 5, **lengkap)
        awal = self._baca_file()
        for kolom, nilai in [("tanggal", ""), ("jam", ":"), ("jam_selesai", None),
                             ("jam", "09:"), ("jam_selesai", "10:3")]:
            with self.subTest(kolom=kolom, nilai=nilai):
                jadwal = lengkap.copy()
                jadwal[kolom] = nilai
                with self.assertRaises(ValueError):
                    self.layanan.tambah_otomatis("Lomba", "Lomba", "Aula", 8, **jadwal)
                with self.assertRaises(ValueError):
                    self.layanan.ubah(acara.id, **jadwal)
                self.assertEqual(self._baca_file(), awal)
        with self.assertRaisesRegex(ValueError, "Tanggal acara wajib"):
            self.layanan.tambah_otomatis("Lomba", "Lomba", "Aula", 8)

    def test_lengkapi_acara_lama(self):
        """Memastikan data lama dapat dibaca dan jadwalnya harus dilengkapi saat diubah"""
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("TICKETING|1|1\nACARA|EVT-0001|Diskusi|Diskusi|Lab|10\n")
        self.layanan.muat()
        with self.assertRaisesRegex(ValueError, "Tanggal acara wajib"):
            self.layanan.ubah("EVT-0001", kuota=12)
        self.layanan.ubah("EVT-0001", tanggal="2026-12-05", jam="09:00", jam_selesai="10:00")
        self.layanan.muat()
        self.assertEqual(self.layanan.ambil("EVT-0001").jam_selesai, "10:00")

    def test_interval_ruangan(self):
        """Menguji jadwal yang bertabrakan, berurutan, serta berbeda ruangan atau tanggal"""
        tambah = self.layanan.tambah_otomatis
        hari = "2026-12-05"
        satu = tambah("Seminar", "Seminar", "Aula", 20, hari, "09:00", "11:00")
        for mulai, selesai in [("08:00", "10:00"), ("10:00", "12:00"),
                               ("09:30", "10:00"), ("08:00", "12:00")]:
            with self.subTest(mulai=mulai), self.assertRaisesRegex(ValueError, "Jadwal bentrok"):
                tambah("Lomba", "Lomba", "AULA", 10, hari, mulai, selesai)
        dua = tambah("Diskusi", "Diskusi", "Aula", 10, hari, "11:00", "12:00")
        tambah("Kelas", "Seminar", "Lab", 10, hari, "09:00", "11:00")
        tambah("Kelas", "Seminar", "Aula", 10, "2026-12-06", "09:00", "11:00")
        with self.assertRaisesRegex(ValueError, "Jadwal bentrok"):
            self.layanan.ubah(dua.id, jam="10:59")
        self.layanan.ubah(satu.id, nama="Seminar baru")
        self.layanan.muat()
        self.assertEqual(self.layanan.ambil(satu.id).jam_selesai, "11:00")
        self.assertEqual(self.layanan.ambil(dua.id).jam, "11:00")

    def test_jam_selesai_tidak_valid(self):
        """Memastikan jam selesai yang kosong, salah format, atau tidak sesuai jam mulai ditolak"""
        for selesai in ["", "25:00", "09:00", "08:59"]:
            with self.subTest(selesai=selesai), self.assertRaises(ValueError):
                self.layanan.tambah_otomatis("Tes", "Seminar", "Lab", 5,
                                              "2026-12-05", "09:00", selesai)

    def test_validasi_jadwal(self):
        """Memeriksa penolakan tanggal dan jam yang tidak valid"""
        for tanggal, jam in [("2026-02-30", "09:00"), ("2026-12-05", "24:00"), ("", "")]:
            with self.subTest(tanggal=tanggal, jam=jam), self.assertRaises(ValueError):
                self.layanan.tambah_otomatis("Seminar", "Seminar", "Aula", 5, tanggal, jam, "12:00")

    def test_crud_dan_id_duplikat(self):
        """Menguji penambahan, perubahan, penghapusan, dan penolakan ID ganda"""
        self.layanan.tambah("evt-0001", "Seminar", "Umum", "Aula", "4", "2026-12-05", "09:00", "10:00")
        with self.assertRaises(ValueError):
            self.layanan.tambah("EVT-0001", "Lainnya", "Umum", "Aula", 5, "2026-12-05", "09:00", "10:00")
        hasil = self.layanan.ubah("EVT-0001", ruangan="Lab", kuota=12)
        self.assertEqual((hasil.ruangan, hasil.kuota), ("Lab", 12))
        self.layanan.hapus("EVT-0001")
        self.assertEqual(self.layanan.cari("id", "EVT-0001"), [])

    def test_validasi_masukan(self):
        """Memastikan data yang tidak sesuai aturan ditolak sebelum disimpan"""
        for kode, nama, kuota in (
            ("EVT-0000", "Python", 2), ("EVT-0001", "   ", 2),
            ("EVT-0001", "Python", -1), ("EVT-0001", "Python", True),
            ("EVT-0001", "Python", "2.5"),
        ):
            with self.subTest(kode=kode, nama=nama, kuota=kuota):
                with self.assertRaises(ValueError):
                    self.layanan.tambah(kode, nama, "Kelas", "Lab", kuota, "2026-12-05", "09:00", "10:00")
        self.assertFalse(self.path.exists())

    def test_cari_nama_id_kategori(self):
        """Menguji pencarian nama, ID, kategori, dan kata kunci yang tidak ditemukan"""
        acara = self.layanan.tambah("EVT-0001", "Seminar Python", "Teknologi", "Aula", 3, "2026-12-05", "09:00", "10:00")
        for kolom, kata in (("nama", " PYTHON "), ("id", "evt-0001"), ("kategori", "noLOgi")):
            with self.subTest(kolom=kolom):
                self.assertEqual(self.layanan.cari(kolom, kata), [acara])
        self.assertEqual(self.layanan.cari("nama", "Java"), [])
        self.assertEqual(self.layanan.cari("id", "0001"), [])

    def test_insertion_sort_angka_dan_stabilitas(self):
        """Menguji pengurutan naik dan turun, kestabilan urutan, serta data asli yang tetap utuh"""
        tambahkan = self.layanan.tambah
        kecil = tambahkan("EVT-0001", "Beta", "Lomba", "Aula", 2, "2026-12-05", "09:00", "10:00")
        besar = tambahkan("EVT-0002", "Alfa", "Lomba", "Aula", 80, "2026-12-06", "09:00", "10:00")
        seri = tambahkan("EVT-0003", "Gama", "Lomba", "Aula", 2, "2026-12-07", "09:00", "10:00")
        data = [kecil, besar, seri]
        self.assertEqual(self.layanan.urutkan(data, kolom="kuota"), [kecil, seri, besar])
        self.assertEqual(self.layanan.urutkan(data, kolom="kuota", menurun=True),
                         [besar, kecil, seri])
        self.assertEqual(self.layanan.urutkan(data, kolom="nama"), [besar, kecil, seri])
        self.assertEqual(data, [kecil, besar, seri])
        self.assertEqual(insertion_sort([], kunci=int), [])

    def test_kuota_dan_npm_peserta(self):
        """Menguji NPM ganda, batas kuota, perubahan kuota, dan pembatalan tiket"""
        kode = "EVT-0001"
        self.layanan.tambah(kode, "Seminar", "Umum", "Aula", 2, "2026-12-05", "09:00", "10:00")
        self.layanan.daftar(kode, "0007", "Nadia", "SI")
        with self.assertRaisesRegex(ValueError, "NPM sudah"):
            self.layanan.daftar(kode, "0007", "Nadia", "SI")
        self.layanan.daftar(kode, "0008", "Raka", "SI")
        with self.assertRaisesRegex(ValueError, "melebihi kuota"):
            self.layanan.daftar(kode, "0009", "Maya", "SI")
        with self.assertRaisesRegex(ValueError, "melebihi kuota"):
            self.layanan.ubah(kode, kuota=1)
        self.layanan.batalkan(kode, "0008")
        self.assertEqual(self.layanan.ambil(kode).sisa, 1)

    def test_persistensi_dan_kosong_valid(self):
        """Memastikan data tersimpan dapat dibaca kembali, termasuk NPM dengan nol di depan dan daftar acara kosong"""
        kode = "EVT-0001"
        self.layanan.tambah(kode, "Kelas Python", "Kelas", "Aula", 3, "2026-12-05", "09:00", "10:00")
        self.layanan.daftar(kode, "0001", "Nadia", "SI")
        baru = LayananTicketing(PenyimpananTXT(self.path), lambda: self.sekarang)
        self.assertEqual(baru.muat(), 1)
        self.assertEqual(baru.ambil(kode).ke_dict(), self.layanan.ambil(kode).ke_dict())
        self.assertEqual(baru.ambil(kode).peserta[0]["npm"], "0001")
        baru.hapus(kode)
        self.assertEqual(self.layanan.muat(), 0)

    def test_file_hilang_kosong_korup(self):
        """Memastikan file hilang atau rusak ditangani tanpa menghilangkan data yang sedang digunakan"""
        with self.assertRaises(FileNotFoundError):
            self.layanan.muat()
        acara = self.layanan.tambah("EVT-0001", "Python", "Kelas", "Lab", 2, "2026-12-05", "09:00", "10:00")
        for isi in ("", "{rusak", '{"versi": 1, "acara": [8]}', '{"versi": true, "acara": []}'):
            with self.subTest(isi=isi):
                with open(self.path, "w", encoding="utf-8") as file:
                    file.write(isi)
                with self.assertRaises(ValueError):
                    self.layanan.muat()
                self.assertEqual(self.layanan.ambil(acara.id), acara)

    def test_gagal_simpan_mempertahankan_snapshot(self):
        """Memastikan data di memori dan file tetap sama jika penyimpanan gagal"""
        acara = self.layanan.tambah("EVT-0001", "Python", "Kelas", "Lab", 2, "2026-12-05", "09:00", "10:00")
        with patch("ticketing.penyimpanan.os.replace", side_effect=OSError("gagal")):
            with self.assertRaises(OSError):
                self.layanan.ubah(acara.id, kuota=5)
        self.assertEqual(self.layanan.ambil(acara.id), acara)
        data_di_file = PenyimpananTXT(self.path).muat()
        self.assertEqual(data_di_file[0].ke_dict(), acara.ke_dict())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_agregasi_kuota(self):
        """Menguji penjumlahan beberapa argumen dan ringkasan data kosong"""
        acara = self.layanan.tambah("EVT-0001", "Python", "Kelas", "Lab", 12, "2026-12-05", "09:00", "10:00")
        self.assertEqual(jumlah_kuota(2, 3, 5), 10)
        self.assertEqual(self.layanan.ringkasan([acara]), (12, 0, 12))
        self.assertEqual(self.layanan.ringkasan([]), (0, 0, 0))

    def test_optimasi_pencarian_id(self):
        """Membandingkan pencarian ID dengan pencarian satu per satu pada 1000 data simulasi"""
        data = [
            self._buat_acara_uji(i)
            for i in range(1, 1001)
        ]
        self.layanan.penyimpanan.simpan(data)
        self.layanan.muat()
        hasil = []
        diperiksa = 0
        for acara in data:
            diperiksa += 1
            if acara.id == "EVT-1000":
                hasil.append(acara)
                break
        self.assertEqual(diperiksa, 1000)
        with patch("ticketing.pengelolaan.linear_search") as pemindaian:
            hasil_indeks = self.layanan.cari("id", "evt-1000")
            self.assertEqual(hasil_indeks[0].ke_dict(), hasil[0].ke_dict())
            pemindaian.assert_not_called()

    def test_status_otomatis_batas_waktu(self):
        """Memastikan status berubah tepat saat jam mulai dan jam selesai tercapai"""
        acara = self.layanan.tambah_otomatis("Seminar", "Seminar", "Aula", 10,
                                              "2026-12-05", "09:00", "11:00")
        awal = self._baca_file()
        for waktu, status in ((datetime(2026, 12, 5, 8, 59, 59), "Akan Datang"),
                              (datetime(2026, 12, 5, 9), "Berlangsung"),
                              (datetime(2026, 12, 5, 10, 59, 59), "Berlangsung"),
                              (datetime(2026, 12, 5, 11), "Selesai"),
                              (datetime(2026, 12, 6), "Selesai")):
            self.sekarang = waktu
            self.assertEqual(self.layanan.status_acara(acara), status)
        self.assertEqual(self._baca_file(), awal)

    def test_tambah_tanggal_dan_jam_lampau(self):
        """Memastikan acara dengan tanggal atau jam yang sudah lewat ditolak, termasuk jam tepat saat ini"""
        tambah = self.layanan.tambah_otomatis
        for tanggal, jam in (("2026-11-30", "13:00"), ("2026-12-01", "11:59"),
                             ("2026-12-01", "12:00")):
            with self.subTest(tanggal=tanggal, jam=jam), self.assertRaises(ValueError):
                tambah("Seminar", "Seminar", "Aula", 10, tanggal, jam, "14:00")
        self.assertFalse(self.path.exists())
        acara = tambah("Seminar", "Seminar", "Aula", 10, "2026-12-01", "12:01", "14:00")
        self.assertEqual(acara.id, "EVT-0001")
        awal = self._baca_file()
        with self.assertRaises(ValueError):
            self.layanan.ubah(acara.id, jam="11:00")
        self.assertEqual(self._baca_file(), awal)

    def test_pembatasan_ubah_hapus(self):
        """Menguji aturan perubahan dan penghapusan sesuai status acara"""
        acara = self.layanan.tambah_otomatis("Seminar", "Seminar", "Aula", 10,
                                              "2026-12-05", "09:00", "11:00")
        self.layanan.ubah(acara.id, kuota=12)
        awal = self._baca_file()
        self.sekarang = datetime(2026, 12, 5, 9)
        with self.assertRaisesRegex(ValueError, "tidak dapat diubah"):
            self.layanan.ubah(acara.id, nama="Baru")
        with self.assertRaisesRegex(ValueError, "tidak dapat dihapus"):
            self.layanan.hapus(acara.id)
        self.sekarang = datetime(2026, 12, 5, 11)
        with self.assertRaisesRegex(ValueError, "tidak dapat diubah"):
            self.layanan.ubah(acara.id, tanggal="2026-12-06")
        self.assertEqual(self._baca_file(), awal)
        self.layanan.hapus(acara.id)
        self.assertEqual(self.layanan.cari(), [])

    def test_pembatasan_tiket(self):
        """Memastikan tiket hanya bisa didaftarkan atau dibatalkan sebelum acara dimulai"""
        acara = self.layanan.tambah_otomatis("Seminar", "Seminar", "Aula", 10,
                                              "2026-12-05", "09:00", "11:00")
        self.layanan.daftar(acara.id, "001", "Nadia", "SI")
        self.layanan.daftar(acara.id, "002", "Raka", "SI")
        self.layanan.batalkan(acara.id, "002")
        awal = self._baca_file()
        for waktu in (datetime(2026, 12, 5, 9), datetime(2026, 12, 5, 11)):
            self.sekarang = waktu
            with self.assertRaises(ValueError):
                self.layanan.daftar(acara.id, "003", "Maya", "SI")
            with self.assertRaises(ValueError):
                self.layanan.batalkan(acara.id, "001")
        self.assertEqual(self._baca_file(), awal)
        self.assertEqual(self.layanan.ambil(acara.id).terdaftar, 1)

    def test_filter_dan_ringkasan_status(self):
        """Memastikan filter dapat digunakan bersama pencarian dan ringkasan tetap menghitung seluruh acara"""
        tambah = self.layanan.tambah_otomatis
        satu = tambah("Seminar A", "Seminar", "Aula", 10, "2026-12-05", "08:00", "09:00")
        dua = tambah("Seminar B", "Seminar", "Aula", 10, "2026-12-05", "09:00", "11:00")
        tiga = tambah("Diskusi C", "Diskusi", "Aula", 10, "2026-12-05", "11:00", "12:00")
        self.layanan.daftar(dua.id, "001", "Nadia", "SI")
        self.sekarang = datetime(2026, 12, 5, 10)
        semua = self.layanan.cari()
        self.assertEqual(self.layanan.filter_status(semua, "Semua"), semua)
        self.assertEqual(self.layanan.filter_status(semua, "Selesai"), [satu])
        self.assertEqual(self.layanan.filter_status(semua, "Berlangsung"), [self.layanan.ambil(dua.id)])
        self.assertEqual(self.layanan.filter_status(semua, "Akan Datang"), [tiga])
        self.assertEqual(self.layanan.filter_status(self.layanan.cari("nama", "Seminar"), "Akan Datang"), [])
        self.assertEqual(self.layanan.ringkasan_status(), {"Total Acara": 3, "Akan Datang": 1,
            "Berlangsung": 1, "Selesai": 1, "Jumlah Peserta": 1, "Jadwal belum lengkap": 0})

    def test_cari_peserta(self):
        """Menguji pencarian nama atau NPM peserta tanpa mengubah data"""
        acara = self.layanan.tambah_otomatis("Seminar", "Seminar", "Aula", 10,
                                              "2026-12-05", "09:00", "11:00")
        self.layanan.daftar(acara.id, "0001", "Nadia Putri", "SI")
        self.layanan.daftar(acara.id, "0002", "Raka Aditya", "Ilkom")
        awal = self._baca_file()
        self.assertEqual(self.layanan.cari_peserta(acara.id, " PUTRI ")[0]["npm"], "0001")
        self.assertEqual(self.layanan.cari_peserta(acara.id, "0002")[0]["nama"], "Raka Aditya")
        self.assertEqual(len(self.layanan.cari_peserta(acara.id, "000")), 2)
        self.assertEqual(len(self.layanan.cari_peserta(acara.id)), 2)
        self.assertEqual(self.layanan.cari_peserta(acara.id, "Maya"), [])
        self.sekarang = datetime(2026, 12, 6)
        self.assertEqual(len(self.layanan.cari_peserta(acara.id)), 2)
        self.assertEqual(self._baca_file(), awal)

    def test_muat_riwayat_dan_jadwal_lama(self):
        """Memastikan acara yang sudah lewat dan data format lama tetap dapat dibaca"""
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("TICKETING|1|2\nACARA|EVT-0001|Seminar|Seminar|Aula|10|2026-11-12|09:00|11:00\n"
                       "PESERTA|EVT-0001|0001|Nadia|SI\nACARA|EVT-0002|Diskusi|Diskusi|Lab|10\n")
        awal = self._baca_file()
        self.assertEqual(self.layanan.muat(), 2)
        self.assertEqual(self.layanan.status_acara(self.layanan.ambil("EVT-0001")), "Selesai")
        self.assertEqual(self.layanan.ambil("EVT-0001").terdaftar, 1)
        self.assertEqual(self.layanan.status_acara(self.layanan.ambil("EVT-0002")), "Jadwal belum lengkap")
        self.assertEqual(self.layanan.ringkasan_status()["Jadwal belum lengkap"], 1)
        with self.assertRaises(ValueError):
            self.layanan.daftar("EVT-0002", "0002", "Raka", "SI")
        self.assertEqual(self._baca_file(), awal)

    @staticmethod
    def _buat_acara_uji(nomor):
        """Membuat objek acara simulasi untuk keperluan pengujian"""
        # Buat objek acara langsung agar tidak perlu menulis file sebanyak 1000 kali
        from ticketing.data_acara import Acara

        return Acara(f"EVT-{nomor:04d}", f"Acara {nomor}", "Demo", "Aula", 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
