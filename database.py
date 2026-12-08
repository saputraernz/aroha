"""
Basis pengetahuan Aroha (SQLite di memori).

Data gejala, CF pakar, aturan, rekomendasi, dan parameter dibaca dari database/data_awal.sql
setiap kali app dijalankan, lalu disimpan di memori. Tidak ada file database yang ditulis,
jadi app bisa jalan di hosting yang file sistemnya hanya-baca (misalnya Vercel).
Mau ubah CF pakar atau aturan? Edit database/data_awal.sql, lalu jalankan ulang / deploy ulang.
"""
import os
import sqlite3

FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_AWAL = os.path.join(FOLDER, "database", "data_awal.sql")

SKEMA = """
CREATE TABLE IF NOT EXISTS kategori (
  kode TEXT PRIMARY KEY,
  nama TEXT NOT NULL,
  nama_indo TEXT NOT NULL,
  deskripsi TEXT NOT NULL,
  jenis TEXT NOT NULL DEFAULT 'love_language' CHECK (jenis IN ('love_language','komunikasi')),
  urutan INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS gejala (
  kode TEXT PRIMARY KEY,
  kategori_kode TEXT NOT NULL REFERENCES kategori(kode) ON UPDATE CASCADE,
  subjek TEXT NOT NULL DEFAULT 'diri' CHECK (subjek IN ('diri','pasangan')),
  pernyataan TEXT NOT NULL,
  cf_pakar REAL NOT NULL,
  sumber TEXT NOT NULL DEFAULT '',
  urutan INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS konversi_likert (
  skor INTEGER PRIMARY KEY,
  cf_user REAL NOT NULL,
  keterangan TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS parameter (
  nama TEXT PRIMARY KEY,
  nilai REAL NOT NULL,
  keterangan TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS aturan_penguat (
  kode TEXT PRIMARY KEY,
  kategori_kode TEXT NOT NULL REFERENCES kategori(kode) ON UPDATE CASCADE,
  gejala_kode TEXT NOT NULL REFERENCES gejala(kode) ON UPDATE CASCADE,
  cf_rule REAL NOT NULL,
  kesimpulan TEXT NOT NULL,
  penjelasan TEXT NOT NULL,
  sumber TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS aturan_lain (
  kode TEXT PRIMARY KEY,
  modul TEXT NOT NULL,
  kondisi TEXT NOT NULL,
  kesimpulan TEXT NOT NULL,
  teks TEXT NOT NULL,
  cf_rule REAL NULL,
  sumber TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS rekomendasi (
  kategori_kode TEXT PRIMARY KEY REFERENCES kategori(kode) ON UPDATE CASCADE ON DELETE CASCADE,
  kode_rule TEXT NOT NULL,
  saran_umum TEXT NOT NULL,
  saran_ldr TEXT NOT NULL
);
"""


def buat_basis_db():
    """Buat database SQLite di memori lalu isi dari data_awal.sql."""
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SKEMA)
    with open(DATA_AWAL, encoding="utf-8") as f:
        con.executescript(f.read())
    con.commit()
    return con


def get_params(con):
    """Semua parameter sebagai dict nama -> float."""
    return {r["nama"]: float(r["nilai"]) for r in con.execute("SELECT nama, nilai FROM parameter")}
