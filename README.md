# FutsalBook

Fondasi aplikasi web reservasi lapangan futsal dan manajemen antrian jadwal untuk tugas UAS Struktur Data.

## Teknologi

- Python dan Flask
- SQLite untuk penyimpanan persisten
- HTML, Jinja2, CSS, dan Vanilla JavaScript
- Queue berbasis linked list, Binary Search Tree, Merge Sort, dan Linear Search sebagai modul demonstrasi

## Menjalankan di Windows

Buka folder proyek di VS Code, lalu jalankan perintah berikut di terminal PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app run --debug
```

Buka alamat yang ditampilkan Flask (umumnya `http://127.0.0.1:5000`). Alternatifnya, jalankan `python app.py`.

## Struktur proyek

```text
app.py                 # konfigurasi dan entry point Flask
database.py            # koneksi dan inisialisasi SQLite
routes/                # route halaman (Blueprint)
data_structures/       # Queue dan Binary Search Tree kustom
algorithms/            # Merge Sort dan Linear Search kustom
templates/             # template Jinja2
static/css/            # stylesheet
static/js/             # interaksi browser
instance/              # database lokal (dibuat otomatis, tidak masuk Git)
```

Database SQLite dan environment virtual lokal dikecualikan dari Git melalui `.gitignore`.

## Status pengembangan

Ini adalah kerangka awal. CRUD booking, autentikasi Admin/Customer, laporan, dan deployment belum diimplementasikan.
