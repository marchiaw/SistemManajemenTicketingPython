"""Berisi fungsi pencarian, pengurutan, dan penjumlahan data"""


def linear_search(data, kata, kolom):
    """Mencari data satu per satu berdasarkan kata kunci dan kolom yang dipilih"""
    # List ini menampung data yang cocok dengan kata kunci
    hasil = []
    for acara in data:
        # getattr membaca atribut berdasarkan nama kolom, misalnya acara.nama
        nilai = getattr(acara, kolom).casefold()
        if kata in nilai:
            # Masukkan data yang cocok ke hasil pencarian
            hasil.append(acara)
    return hasil


def insertion_sort(data, kunci, menurun=False):
    """Mengurutkan salinan data dengan menyisipkan setiap data ke posisi yang sesuai"""
    hasil = list(data)

    # Bagian kiri dianggap sudah urut, data yang berikutnya disisipkan ke posisi yang sesuai
    for i in range(1, len(hasil)):
        item = hasil[i]
        nilai = kunci(item)
        posisi = i

        while posisi > 0:
            nilai_kiri = kunci(hasil[posisi - 1])
            if menurun:
                perlu_geser = nilai_kiri < nilai
            else:
                perlu_geser = nilai_kiri > nilai

            if not perlu_geser:
                break
            # Menggeser data ke kanan sampai posisi yang sesuai ditemukan
            hasil[posisi] = hasil[posisi - 1]
            posisi -= 1

        # Sisipkan data pada posisi yang sudah ditemukan
        hasil[posisi] = item

    return hasil


def jumlah_kuota(*angka):
    """Menjumlahkan semua angka yang diberikan, Jumlah argumen bisa berbeda berbeda"""
    return sum(angka)
