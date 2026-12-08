# Aroha

Sistem pakar love language dan kualitas komunikasi pasangan.
Metodenya forward chaining dan certainty factor.

Dibuat oleh Ernz Saputra (181231052) dan Putri Handayani (181231060).

## Menjalankan di laptop

Yang dibutuhkan cuma **Python 3.9 atau lebih baru**.

**Windows:** klik dua kali `jalankan.bat`.

**Lewat terminal:**

```
pip install -r requirements.txt
python app.py
```

Browser akan terbuka sendiri ke http://127.0.0.1:5000. Untuk berhenti, tekan `CTRL + C` di terminal.

## Upload ke internet (GitHub + Vercel, gratis)

1. **GitHub:** buat repository baru (misalnya `aroha`), lalu klik **uploading an existing file**.
   Seret semua isi folder ini (bukan foldernya) ke halaman itu, lalu klik **Commit changes**.
2. **Vercel:** masuk ke vercel.com pakai akun GitHub, klik **Add New → Project**,
   pilih repository `aroha`, lalu klik **Deploy**. Tidak perlu mengubah pengaturan apa pun.
3. Setelah selesai, websitenya bisa dibuka di alamat `nama-project.vercel.app`.

Setiap kali ada file yang diubah di GitHub, Vercel otomatis memperbarui websitenya.

## Cara kerja penyimpanan

- **Basis pengetahuan** (88 gejala, CF pakar, aturan, rekomendasi, parameter) ada di
  `database/data_awal.sql`. Saat app jalan, isinya dimuat ke memori. Tidak ada file database yang ditulis.
- **Jawaban tes tidak disimpan di server.** Jawaban dimasukkan ke link hasil (`/hasil?j=...`),
  jadi link hasil bisa dibagikan dan dibuka lagi kapan saja, dan hasilnya dihitung ulang saat dibuka.

## Isi folder

| File / folder | Isinya |
|---|---|
| `app.py` | Semua halaman (route) |
| `inferensi.py` | Mesin inferensi: forward chaining, CF kombinasi, aturan RT, RB, RC, RD, RE |
| `database.py` | Skema tabel dan pemuatan basis pengetahuan ke memori |
| `database/data_awal.sql` | Data basis pengetahuan |
| `konten.py` | Credit, teks penjelasan lima love language, ikon, format angka |
| `templates/` | Tampilan HTML (Jinja2) |
| `public/static/` | CSS, JavaScript, font, musik pembuka |
| `svg/` | Ilustrasi beranda dan animasi pembuka |

## Yang sering diubah

- **Credit** (nama, NIM, prodi, kampus, dosen): `CREDIT` di `konten.py`.
- **Jumlah pertanyaan per halaman**: `PER_HALAMAN` di `app.py` (bawaan 8).
- **CF pakar, aturan, rekomendasi, parameter**: `database/data_awal.sql`.
  Catatan: kalau jumlah gejala diubah, link hasil lama tidak bisa dibuka lagi.
