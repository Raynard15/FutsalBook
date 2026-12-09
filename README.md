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

## Skema database awal

- `courts`: nama lapangan, jenis permukaan, tarif per jam, dan status operasional.
- `bookings`: kode booking, pelanggan, lapangan (`court_id`), tanggal, jam mulai,
  durasi, dan status (`menunggu`, `dikonfirmasi`, `selesai`, atau `dibatalkan`).
- `users`: username unik, hash password, dan role (`owner` atau `kasir`).
- Satu lapangan dapat memiliki banyak booking. Lapangan yang sudah dipakai booking
  tidak dapat dihapus (foreign key `ON DELETE RESTRICT`).

`init_db()` membuat kedua tabel secara otomatis. Jika database masih memakai skema
starter dengan kolom `field_name`, inisialisasi memindahkan nama lapangan ke tabel
`courts` dan menghubungkan booking lama melalui `court_id`.

## Status pengembangan

CRUD lapangan, pembuatan/edit/pembatalan/penyelesaian booking, pencarian
BST/Linear Search, pengurutan Merge Sort, monitoring Queue, laporan berperiode,
serta login Owner/Kasir sudah tersedia. Deployment masih menjadi tahap berikutnya.

## Login Owner dan Kasir

Pada kunjungan pertama, aplikasi membuka `/setup`. Buat username dan password untuk
Owner dan Kasir (password minimal 8 karakter); setelah disimpan, setup tidak dapat
diakses lagi selama tabel akun berisi data. Password disimpan dalam bentuk hash.

- **Owner:** mengelola data lapangan, booking, dan monitoring.
- **Kasir:** membuat/mencari/membatalkan booking dan memproses antrian. Halaman CRUD
  lapangan hanya dapat diakses Owner.
- Kedua role berbagi database booking yang sama.

Laporan dapat difilter berdasarkan tanggal. Pendapatan terealisasi dihitung dari
booking selesai, sedangkan booking terkonfirmasi ditampilkan sebagai estimasi aktif.

Untuk deployment, atur environment variable `FUTSALBOOK_SECRET_KEY` dengan nilai
acak yang rahasia dan tetap sama pada seluruh worker aplikasi. Jika tidak diatur,
aplikasi membuat secret sementara untuk penggunaan lokal.

## Alur booking dan algoritma

- Booking tanpa bentrok langsung berstatus `dikonfirmasi`; booking yang beririsan
  dengan jadwal terkonfirmasi atau antrian sebelumnya berstatus `menunggu`.
- Monitoring memproses booking menunggu berdasarkan urutan masuk (FIFO). Booking
  terdepan hanya dapat disetujui bila lapangan tersedia dan slot tidak lagi bentrok.
- Pencarian kode booking menggunakan BST; pencarian sebagian nama menggunakan
  Linear Search. Merge Sort mengurutkan jadwal, tarif total, atau nama.
- Halaman booking menampilkan jumlah perbandingan pencarian, pembentukan BST,
  dan Merge Sort, serta langkah Merge Sort.
- Database SQLite menjadi sumber data persisten. BST dan Queue dibangun ulang dari
  SQLite pada request terkait agar sinkron setelah aplikasi dimulai ulang.
