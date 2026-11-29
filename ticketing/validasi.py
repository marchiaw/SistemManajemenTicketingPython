"""Memeriksa masukan formulir dan isi file TXT."""


from datetime import datetime  # Memeriksa tanggal kalender dan jam 24 jam.


def jadwal_acara(tanggal, jam):
    """Periksa dua isian jadwal dan kembalikan tanggal serta jam yang seragam."""
    try:
        jadwal = datetime.strptime(f"{tanggal.strip()} {jam.strip()}", "%Y-%m-%d %H:%M")
    except (ValueError, AttributeError) as error:
        raise ValueError("Isi tanggal dan jam yang valid, misalnya 2026-12-05 dan 09:30.") from error
    return jadwal.date().isoformat(), jadwal.strftime("%H:%M")


def teks(nilai, label):
    """Kembalikan teks yang sudah dirapikan. label dipakai pada pesan kesalahan."""
    if not isinstance(nilai, str):
        raise ValueError(f"{label} harus berupa teks.")

    nilai = nilai.strip()
    if not nilai or len(nilai) > 100 or not nilai.isprintable():
        raise ValueError(f"{label} harus berisi 1–100 karakter yang dapat dicetak.")
    return nilai


def id_acara(nilai):
    """Kembalikan ID dalam format EVT-0001 sampai EVT-9999."""
    kode = teks(nilai, "ID acara").upper()
    angka = kode[4:]
    if not kode.startswith("EVT-") or len(angka) != 4:
        raise ValueError("ID harus berformat EVT-0001 sampai EVT-9999.")
    if not angka.isascii() or not angka.isdigit() or angka == "0000":
        raise ValueError("ID harus berformat EVT-0001 sampai EVT-9999.")
    return kode


def kuota_acara(nilai):
    """Ubah teks angka dari formulir menjadi integer dan periksa batas kuota."""
    if isinstance(nilai, str):
        nilai = nilai.strip()
        if nilai.isascii() and nilai.isdigit() and len(nilai) <= 6:
            nilai = int(nilai)

    if type(nilai) is not int or not 1 <= nilai <= 999999:
        raise ValueError("Kuota harus berupa bilangan bulat 1–999999.")
    return nilai


def npm_peserta(nilai):
    """Kembalikan NPM sebagai teks agar angka nol di depan tetap ada."""
    npm = teks(nilai, "NPM")
    if not npm.isascii() or not npm.isdigit() or len(npm) > 20:
        raise ValueError("NPM harus terdiri dari 1–20 digit.")
    return npm


def buat_peserta(npm, nama, prodi):
    """Periksa tiga masukan peserta dan kembalikan hasilnya sebagai dictionary."""
    return {
        "npm": npm_peserta(npm),
        "nama": teks(nama, "Nama peserta"),
        "prodi": teks(prodi, "Program studi"),
    }


def wajib_jadwal(tanggal, jam, jam_selesai):
    """Tolak jadwal kosong atau sebagian sebelum acara ditambah atau diubah."""
    if not isinstance(tanggal, str) or not tanggal.strip():
        raise ValueError("Tanggal acara wajib dipilih.")
    for nilai, label in ((jam, "Jam mulai"), (jam_selesai, "Jam selesai")):
        if not isinstance(nilai, str) or nilai.strip() in ("", ":"):
            raise ValueError(f"{label} wajib diisi.")
        bagian = nilai.split(":")
        if len(bagian) != 2 or any(len(angka) != 2 or not angka.isdigit() for angka in bagian):
            raise ValueError(f"Lengkapi {label.lower()} dengan dua angka jam dan dua angka menit.")
