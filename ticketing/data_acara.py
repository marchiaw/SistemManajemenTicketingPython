"""Berisi class Acara dan fungsi pemeriksaan data"""


from datetime import datetime  # Memeriksa tanggal kalender dan jam 24 jam


def jadwal_acara(tanggal, jam):
    """Memeriksa tanggal dan jam lalu menyeragamkan formatnya"""
    try:
        jadwal = datetime.strptime(f"{tanggal.strip()} {jam.strip()}", "%Y-%m-%d %H:%M")
    except (ValueError, AttributeError) as error:
        raise ValueError("Isi tanggal dan jam yang valid, misalnya 2026-12-05 dan 09:30") from error
    return jadwal.date().isoformat(), jadwal.strftime("%H:%M")


def teks(nilai, label):
    """Memeriksa dan merapikan teks. Nama kolom digunakan pada pesan kesalahan"""
    if not isinstance(nilai, str):
        raise ValueError(f"{label} harus berupa teks.")

    nilai = nilai.strip()
    if not nilai or len(nilai) > 100 or not nilai.isprintable():
        raise ValueError(f"{label} harus berisi 1-100 karakter yang dapat dicetak")
    return nilai


def id_acara(nilai):
    """Memastikan ID acara sesuai dengan format EVT-0001 sampai EVT-9999"""
    kode = teks(nilai, "ID acara").upper()
    angka = kode[4:]
    if not kode.startswith("EVT-") or len(angka) != 4:
        raise ValueError("ID harus berformat EVT-0001 sampai EVT-9999")
    if not angka.isascii() or not angka.isdigit() or angka == "0000":
        raise ValueError("ID harus berformat EVT-0001 sampai EVT-9999")
    return kode


def kuota_acara(nilai):
    """Mengubah masukan kuota menjadi bilangan bulat dan memeriksa batas nilainya"""
    if isinstance(nilai, str):
        nilai = nilai.strip()
        if nilai.isascii() and nilai.isdigit() and len(nilai) <= 6:
            nilai = int(nilai)

    if type(nilai) is not int or not 1 <= nilai <= 999999:
        raise ValueError("Kuota harus berupa bilangan bulat 1-999999")
    return nilai


def npm_peserta(nilai):
    """Memeriksa NPM dan menyimpannya sebagai teks agar angka nol di depan tidak hilang"""
    npm = teks(nilai, "NPM")
    if not npm.isascii() or not npm.isdigit() or len(npm) > 20:
        raise ValueError("NPM harus terdiri dari 1-20 digit.")
    return npm


def buat_peserta(npm, nama, prodi):
    """Memeriksa NPM, nama, dan program studi lalu membentuk dictionary peserta"""
    return {
        "npm": npm_peserta(npm),
        "nama": teks(nama, "Nama peserta"),
        "prodi": teks(prodi, "Program studi"),
    }


def wajib_jadwal(tanggal, jam, jam_selesai):
    """Memastikan tanggal, jam mulai, dan jam selesai sudah diisi dengan lengkap"""
    if not isinstance(tanggal, str) or not tanggal.strip():
        raise ValueError("Tanggal acara wajib dipilih")
    for nilai, label in ((jam, "Jam mulai"), (jam_selesai, "Jam selesai")):
        if not isinstance(nilai, str) or nilai.strip() in ("", ":"):
            raise ValueError(f"{label} wajib diisi")
        bagian = nilai.split(":")
        if len(bagian) != 2 or any(len(angka) != 2 or not angka.isdigit() for angka in bagian):
            raise ValueError(f"Lengkapi {label.lower()} dengan dua angka jam dan dua angka menit")


def jadwal_masa_depan(tanggal, jam, sekarang):
    """Memastikan waktu mulai acara baru atau jadwal yang diubah belum lewat"""
    mulai = datetime.fromisoformat(f"{tanggal}T{jam}")
    if mulai.date() < sekarang.date():
        raise ValueError("Tanggal acara tidak boleh sebelum hari ini")
    if mulai <= sekarang:
        raise ValueError("Jam mulai acara harus lebih akhir dari waktu sekarang")


class Acara:
    """Mewakili satu acara beserta jadwal, kuota, dan daftar pesertanya"""

    def __init__(self, id, nama, kategori, ruangan, kuota, peserta=None, tanggal=None, jam=None, jam_selesai=None):
        """Memeriksa data masukan sebelum menyimpannya sebagai atribut acara"""
        self.id = id_acara(id)
        self.nama = teks(nama, "Nama acara")
        self.kategori = teks(kategori, "Kategori")
        self.ruangan = teks(ruangan, "Ruangan")
        self.kuota = kuota_acara(kuota)
        # File lama belum mempunyai kolom jadwal
        self.tanggal, self.jam = "", ""
        if tanggal is not None or jam is not None:
            self.tanggal, self.jam = jadwal_acara(tanggal, jam)
        self.jam_selesai = ""
        if jam_selesai is not None:
            _, self.jam_selesai = jadwal_acara(tanggal, jam_selesai)
            if self.jam_selesai <= self.jam:
                raise ValueError("Jam selesai harus lebih akhir dari jam mulai pada hari yang sama")
        self.peserta = []
        npm_terdaftar = set()

        for orang in peserta or []:
            orang = buat_peserta(**orang)
            npm = orang["npm"]
            if npm in npm_terdaftar:
                raise ValueError("NPM sudah terdaftar di acara ini")
            npm_terdaftar.add(npm)
            self.peserta.append(orang)

        if self.terdaftar > self.kuota:
            raise ValueError("Jumlah peserta melebihi kuota acara")

    def status_pada(self, sekarang):
        """Menentukan status berdasarkan waktu yang diberikan. Status tidak disimpan ke TXT"""
        if not (self.tanggal and self.jam and self.jam_selesai):
            return "Jadwal belum lengkap"
        mulai = datetime.fromisoformat(f"{self.tanggal}T{self.jam}")
        selesai = datetime.fromisoformat(f"{self.tanggal}T{self.jam_selesai}")
        if sekarang < mulai:
            return "Akan Datang"
        if sekarang < selesai:
            return "Berlangsung"
        return "Selesai"

    @property
    def terdaftar(self):
        """Menghitung jumlah peserta yang sudah terdaftar"""
        return len(self.peserta)

    @property
    def sisa(self):
        """Menghitung sisa kuota dari kuota acara dikurangi jumlah peserta"""
        return self.kuota - self.terdaftar

    def ke_dict(self):
        """Membuat salinan data acara dalam bentuk dictionary"""
        return {
            "id": self.id,
            "nama": self.nama,
            "kategori": self.kategori,
            "ruangan": self.ruangan,
            "kuota": self.kuota,
            "tanggal": self.tanggal or None,
            "jam": self.jam or None,
            "jam_selesai": self.jam_selesai or None,
            "peserta": [orang.copy() for orang in self.peserta],
        }
