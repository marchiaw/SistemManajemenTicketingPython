"""File utama untuk menjalankan aplikasi Ticketing FMIPA"""

# Tkinter digunakan untuk membuat jendela utama dan menangani kesalahan saat membukanya
import tkinter as tk
# Path menentukan lokasi data berdasarkan folder proyek
from pathlib import Path

# Mengambil modul layanan, penyimpanan, dan tampilan aplikasi
from ticketing.pengelolaan import LayananTicketing
from ticketing.penyimpanan import PenyimpananTXT
from ticketing.tampilan import TicketingUI


def main():
    """Menyiapkan penyimpanan, layanan, dan jendela utama aplikasi"""
    folder_data = Path(__file__).resolve().parent / "data"
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"Jendela aplikasi tidak dapat dibuka ({error}).")
        return 1

    layanan = LayananTicketing(PenyimpananTXT(folder_data / "acara.txt"))
    TicketingUI(root, layanan)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
