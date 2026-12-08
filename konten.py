"""
Isi statis untuk halaman publik: credit, penjelasan lima love language, ikon, ilustrasi, dan format angka.
Teks di sini bebas diubah.
"""
import os
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

from markupsafe import Markup

FOLDER = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Credit (tampil di footer dan di halaman Tentang). Bagian yang dikosongkan ('') tidak ditampilkan.
# ---------------------------------------------------------------------------
CREDIT = {
    # Tambah baris baru untuk tiap anggota kelompok.
    "anggota": [
        {"nama": "Ernz Saputra", "nim": "181231052"},
        {"nama": "Putri Handayani", "nim": "181231060"},
    ],
    "prodi": "",    # contoh: 'S-1 Matematika'
    "kampus": "",   # contoh: 'Universitas Airlangga'
    "matkul": "",   # contoh: 'Kecerdasan Buatan'
    "dosen": "",    # nama dosen pengampu atau pembimbing
    "tahun": "2026",
}


def gabung(nama):
    """'A', 'A dan B', 'A, B, dan C'."""
    nama = list(nama)
    if len(nama) <= 2:
        return " dan ".join(nama)
    return ", ".join(nama[:-1]) + ", dan " + nama[-1]


def credit_nama():
    """Hasilnya: 'Nama A (NIM) dan Nama B (NIM)'."""
    daftar = []
    for a in CREDIT.get("anggota", []):
        nm = (a.get("nama") or "").strip()
        if not nm:
            continue
        nim = (a.get("nim") or "").strip()
        daftar.append(nm + (f" ({nim})" if nim else ""))
    return gabung(daftar)


# ---------------------------------------------------------------------------
# Format angka gaya Indonesia: 0,8604
# ---------------------------------------------------------------------------
def _fmt(x, d):
    q = Decimal(repr(float(x or 0))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:,.{d}f}"
    return s.replace(",", "#").replace(".", ",").replace("#", ".")


def f4(x):
    return _fmt(x, 4)


def f2(x):
    return _fmt(x, 2)


def cf_tampil(x):
    """
    Nilai CF untuk ditampilkan dalam persen, 2 desimal, dibulatkan ke BAWAH: 0,99018 -> 99,01%.
    CF kombinasi tidak pernah mencapai 1 (CF pakar tertinggi 0,9), jadi 0,99998 ditampilkan 99,99%,
    bukan 100,00%. Urutan tetap memakai nilai lengkapnya.
    """
    q = (Decimal(repr(float(x or 0))) * 100).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return f"{q:.2f}".replace(".", ",") + "%"


# ---------------------------------------------------------------------------
# Tampilan
# ---------------------------------------------------------------------------
TAGLINE = {
    "WOA": '"Bilang dong kalau sayang."',
    "QT": '"Yang penting kita bareng."',
    "AOS": '"Sayang itu dibuktiin, bukan diomongin."',
    "PT": '"Peluk dulu, baru ngobrol."',
    "RG": '"Bukan soal harganya, tapi ingetnya."',
}


def ll_tagline(kode):
    return TAGLINE.get(kode, "")


def kelas_pill(k):
    return {"Tinggi": "good", "Sedang": "warn", "Rendah": "crit"}.get(k, "neutral")


def kelas_icon(k):
    return {"Tinggi": "▲", "Sedang": "■", "Rendah": "▼"}.get(k, "")


KONTEN_LL = {
    "WOA": {
        "ringkas": "Pujian, ucapan sayang, dan kata-kata dukungan.",
        "rasa": ["Dipuji dengan tulus, bukan basa-basi", "Dikirimi pesan atau ucapan sayang", "Disemangati waktu lagi capek atau ragu"],
        "cara": ["Bilang terima kasih untuk hal-hal kecil", "Puji usahanya, bukan cuma hasilnya", "Kirim pesan singkat tanpa nunggu momen khusus"],
        "hindari": ["Kritik yang kasar atau merendahkan", "Diam saja waktu dia butuh diyakinkan", "Candaan yang menyinggung"],
    },
    "QT": {
        "ringkas": "Waktu berdua dan perhatian penuh.",
        "rasa": ["Ditemani tanpa disambi main HP", "Ngobrol lama dari hati ke hati", "Punya waktu khusus yang memang disiapkan buat berdua"],
        "cara": ["Jadwalkan waktu berdua, lalu tepati", "Simpan HP waktu lagi bareng", "Lakukan kegiatan sederhana bareng, misalnya masak atau jalan sore"],
        "hindari": ["Sering membatalkan janji", "Hadir tapi pikirannya ke mana-mana", "Lama tanpa kabar atau waktu bersama"],
    },
    "AOS": {
        "ringkas": "Bantuan dan tindakan nyata.",
        "rasa": ["Dibantu tanpa harus minta", "Urusanmu ikut dipikirkan dan diringankan", "Janji kecil ditepati"],
        "cara": ["Ambil alih satu tugas yang bikin dia repot", 'Tanya "ada yang bisa aku bantu?", lalu kerjakan', "Ingat hal kecil yang dia butuhkan"],
        "hindari": ["Janji membantu tapi nggak jadi", "Membiarkan dia mengerjakan semuanya sendiri", "Membantu sambil mengeluh"],
    },
    "PT": {
        "ringkas": "Pelukan, genggaman tangan, dan kedekatan fisik.",
        "rasa": ["Dipeluk waktu ketemu atau waktu lagi sedih", "Digandeng waktu jalan bareng", "Duduk berdekatan"],
        "cara": ["Sapa dengan pelukan atau genggaman tangan", "Usap pundaknya waktu dia capek", "Selalu hormati batas nyamannya"],
        "hindari": ["Menjauh atau dingin secara fisik", "Menolak sentuhan tanpa penjelasan", "Lama nggak ketemu tanpa pengganti kedekatan"],
    },
    "RG": {
        "ringkas": "Hadiah kecil yang bermakna.",
        "rasa": ["Diberi sesuatu yang menunjukkan kamu diingat", "Momen penting dirayakan", "Hadiah sederhana yang dipilih dengan niat"],
        "cara": ["Bawakan hal kecil yang dia suka", "Catat tanggal penting dan siapkan sesuatu", "Utamakan maknanya, bukan harganya"],
        "hindari": ["Lupa momen penting", "Hadiah yang asal-asalan", "Menganggap hadiah itu nggak penting"],
    },
}

_IKON = {
    "WOA": '<path d="M4 5h16v11h-9l-5 4v-4H4z"/><path d="M12 13.2c-2.6-1.7-2.9-4.2-1.3-4.7.7-.2 1.1.2 1.3.6.2-.4.6-.8 1.3-.6 1.6.5 1.3 3-1.3 4.7z"/>',
    "QT": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "AOS": '<path d="M3 18h18"/><path d="M5 18a7 7 0 0 1 14 0"/><path d="M12 11V8.5"/><circle cx="12" cy="7.3" r="1.2"/>',
    "PT": '<circle cx="8.5" cy="7.5" r="3"/><circle cx="15.5" cy="7.5" r="3"/><path d="M3 20c0-4 2.4-7 5.5-7 1.4 0 2.6.6 3.5 1.6.9-1 2.1-1.6 3.5-1.6 3.1 0 5.5 3 5.5 7"/>',
    "RG": '<path d="M4 11h16v9H4z"/><path d="M3 7.5h18V11H3z"/><path d="M12 7.5V20"/><path d="M12 7.5C10.5 4 7 4 7 6s3 1.5 5 1.5zM12 7.5C13.5 4 17 4 17 6s-3 1.5-5 1.5z"/>',
}
_IKON_DEFAULT = '<path d="M12 20C5 15 4 9 8 7.5c2-.7 3.4.6 4 1.8.6-1.2 2-2.5 4-1.8 4 1.5 3 7.5-4 12.5z"/>'


def ll_svg(kode):
    """Ikon garis untuk tiap love language."""
    return Markup('<span class="ll-ico" aria-hidden="true"><svg viewBox="0 0 24 24">'
                  + _IKON.get(kode, _IKON_DEFAULT) + "</svg></span>")


def _svg(nama):
    with open(os.path.join(FOLDER, "svg", nama), encoding="utf-8") as f:
        return Markup(f.read())


def ilustrasi_duo():
    """Ilustrasi dua orang memegang satu hati (beranda)."""
    return _svg("ilustrasi_duo.svg")


def ilustrasi_peluk():
    """Ilustrasi animasi pembuka: dua orang berpelukan, lalu hati terisi hati-hati kecil."""
    return _svg("ilustrasi_peluk.svg")
