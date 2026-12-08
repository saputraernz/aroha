"""
Aroha – Sistem pakar love language dan kualitas komunikasi
Forward chaining + Certainty Factor (versi Python / Flask)

Cara menjalankan di laptop:
    pip install -r requirements.txt
    python app.py
Lalu buka http://127.0.0.1:5000 (browser biasanya terbuka sendiri).

Online: siap di-deploy ke Vercel (lihat README.md). App ini tidak menulis file apa pun:
basis pengetahuan dibaca dari database/data_awal.sql ke memori, dan jawaban tes disimpan
di link hasil (/hasil?j=...), bukan di database.
"""
import os
import re
import threading
import webbrowser

from flask import Flask, redirect, render_template, request, url_for
from markupsafe import Markup, escape

import konten
from database import buat_basis_db
from inferensi import inferensi, load_basis, urutan_kuesioner

FOLDER = os.path.dirname(os.path.abspath(__file__))

# File statis ada di public/static: di Vercel folder public/ disajikan langsung lewat CDN,
# di laptop disajikan oleh Flask di alamat yang sama (/static/...).
app = Flask(__name__, static_folder=os.path.join("public", "static"), static_url_path="/static",
            template_folder="templates")

# Basis pengetahuan dimuat sekali saat app mulai, lalu dipakai bersama (hanya dibaca).
BASIS = load_basis(buat_basis_db())

# Urutan kode gejala untuk menyimpan jawaban di link hasil: satu angka (1-5) per gejala.
KODE_URUT = sorted(g["kode"] for g in BASIS["gejala"])
STATUS = ("pacaran", "tunangan", "menikah")
CHAT = ("rendah", "sedang", "tinggi")


# ===========================================================================
# Helper
# ===========================================================================
def show_flash():
    """Pesan kesalahan dikirim lewat ?galat=KODE (tanpa session/cookie)."""
    kode = request.args.get("galat", "")
    if not re.fullmatch(r"[A-Z][0-9]{2,3}", kode):
        return ""
    msg = "Semua pernyataan wajib dijawab. Pernyataan %s belum terisi." % kode
    return Markup('<div class="flash crit" role="status">%s</div>' % escape(msg))


def asset(path):
    """URL file statis + ?v=waktu-ubah supaya browser tidak memakai CSS/JS lama."""
    try:
        v = int(os.path.getmtime(os.path.join(app.static_folder, path)))
    except OSError:
        v = 0
    return url_for("static", filename=path, v=v)


@app.context_processor
def helper_template():
    return dict(
        show_flash=show_flash, asset=asset,
        f4=konten.f4, f2=konten.f2, cf_tampil=konten.cf_tampil, ll_svg=konten.ll_svg, ll_tagline=konten.ll_tagline,
        kelas_pill=konten.kelas_pill, kelas_icon=konten.kelas_icon, gabung=konten.gabung,
        credit=konten.CREDIT, credit_nama=konten.credit_nama(),
    )


def love_language(basis):
    return [k for k in basis["kategori"] if k["jenis"] == "love_language"]


# ===========================================================================
# Halaman publik
# ===========================================================================
@app.route("/")
def beranda():
    basis = BASIS
    return render_template(
        "index.html", page="beranda", hide_cta=True, splash=True,
        jumlah_soal=len(basis["gejala"]), love_language=love_language(basis), konten_ll=konten.KONTEN_LL,
        ilustrasi_duo=konten.ilustrasi_duo(), ilustrasi_peluk=konten.ilustrasi_peluk(),
    )


@app.route("/love-language")
def halaman_love_language():
    basis = BASIS
    return render_template("love_language.html", page="love-language",
                           love_language=love_language(basis), konten_ll=konten.KONTEN_LL)


@app.route("/tentang")
def tentang():
    return render_template("tentang.html", page="tentang")


PER_HALAMAN = 8  # jumlah pertanyaan per halaman
NAMA_BAGIAN = {"diri": "Tentang kamu", "pasangan": "Tentang pasanganmu", "kom": "Komunikasi kalian"}


def bagian_dari(g):
    if g["kategori_kode"] == "KOM":
        return "kom"
    return "pasangan" if g["subjek"] == "pasangan" else "diri"


@app.route("/konsultasi")
def konsultasi():
    basis = BASIS
    butir = urutan_kuesioner(basis)
    jumlah_bagian = {}
    for g in butir:
        b = bagian_dari(g)
        jumlah_bagian[b] = jumlah_bagian.get(b, 0) + 1

    # Halaman baru dimulai tiap 8 pertanyaan atau saat bagiannya berganti.
    halaman = []
    for i, g in enumerate(butir):
        g = dict(g, _no=i + 1)
        b = bagian_dari(g)
        if not halaman or halaman[-1]["bagian"] != b or len(halaman[-1]["butir"]) >= PER_HALAMAN:
            halaman.append({"bagian": b, "butir": []})
        halaman[-1]["butir"].append(g)

    return render_template(
        "konsultasi.html", page="tes", hide_cta=True, scripts=["js/konsultasi.js"],
        total=len(butir), halaman=halaman, jumlah_bagian=jumlah_bagian, nama_bagian=NAMA_BAGIAN,
        likert=basis["likert"],
    )


@app.route("/proses", methods=["GET", "POST"])
def proses():
    """Validasi jawaban, lalu arahkan ke link hasil yang memuat semua jawaban."""
    if request.method != "POST":
        return redirect(url_for("konsultasi"))
    f = request.form
    digit = []
    for kode in KODE_URUT:
        raw = (f.get("jawaban[%s]" % kode) or "").strip()
        if raw not in ("1", "2", "3", "4", "5"):
            return redirect(url_for("konsultasi", galat=kode))
        digit.append(raw)
    durasi = (f.get("durasi") or "").strip()
    param = {
        "j": "".join(digit),
        "s": f.get("status") if f.get("status") in STATUS else "pacaran",
        "ldr": "ya" if f.get("ldr") == "ya" else "tidak",
        "chat": f.get("chat") if f.get("chat") in CHAT else "sedang",
    }
    if re.fullmatch(r"[0-9]{1,4}", durasi):
        param["d"] = str(min(600, int(durasi)))
    nama = (f.get("nama") or "").strip()[:80]
    if nama:
        param["n"] = nama
    return redirect(url_for("hasil", **param))


def baca_link_hasil(args):
    """Baca jawaban dan konteks dari link hasil. Mengembalikan (jawaban, konteks) atau None kalau link rusak."""
    j = args.get("j", "")
    if len(j) != len(KODE_URUT) or not re.fullmatch(r"[1-5]+", j):
        return None
    jawaban = {kode: int(skor) for kode, skor in zip(KODE_URUT, j)}
    durasi = args.get("d", "")
    konteks = {
        "status": args.get("s") if args.get("s") in STATUS else "pacaran",
        "ldr": "ya" if args.get("ldr") == "ya" else "tidak",
        "durasi": min(600, int(durasi)) if re.fullmatch(r"[0-9]{1,4}", durasi) else None,
        "chat": args.get("chat") if args.get("chat") in CHAT else "sedang",
        "nama": (args.get("n") or "").strip()[:80],
    }
    return jawaban, konteks


@app.route("/hasil")
def hasil():
    data = baca_link_hasil(request.args)
    if not data:
        return render_template("tidak_ditemukan.html", page="hasil", hide_cta=True,
                               title="Hasil tidak ditemukan"), 404
    jawaban, konteks = data
    h = inferensi(BASIS, jawaban, konteks)

    kat = {k["kode"]: k for k in h["kategori"]}
    rank = [kat[c] for c in h["peringkat"]]
    d = kat[h["dominan"]] if h.get("dominan") else None
    ps = h["persepsi"]
    ps_kat = {k["kode"]: k for k in ps["kategori"]}
    ps_rank = [ps_kat[x] for x in ps["peringkat"]]
    set_a = [kat[x] for x in h["dominan_set"]]
    set_b = [ps_kat[x] for x in ps["dominan_set"]]

    P = h["parameter"]
    return render_template(
        "hasil.html", page="hasil", hide_cta=True,
        title=(konten.gabung(k["nama"] for k in set_a) if set_a else "Hasil") + " – Hasil tes Aroha",
        h=h, rank=rank, d=d, kom=h["komunikasi"], c=h["kecocokan"], ps=ps, ps_rank=ps_rank,
        set_a=set_a, set_b=set_b, status_a=h["status"], status_b=ps["status"],
        kode_set_a=[k["kode"] for k in set_a], kode_set_b=[k["kode"] for k in set_b],
        nama_set_a=konten.gabung(k["nama"] for k in set_a), nama_set_b=konten.gabung(k["nama"] for k in set_b),
        kon=konteks, nama=konteks["nama"], P=P, ambang=int(P["ambang"]),
        selisih_teks=str(P.get("selisih", 0.05)).replace(".", ","),
        jumlah_jawaban=len(jawaban),
        kelas_teks={"Tinggi": "Komunikasi kalian sudah baik",
                    "Sedang": "Komunikasi kalian lumayan, masih bisa ditingkatkan",
                    "Rendah": "Komunikasi kalian perlu lebih diperhatikan"},
        kode_catatan=", ".join(x["kode"] for x in h["catatan"]),
        kode_saran=", ".join(dict.fromkeys(x["kode"] for x in h["saran"])),
    )


@app.errorhandler(404)
def tidak_ada(_e):
    return render_template("tidak_ditemukan.html", title="Halaman tidak ditemukan", hide_cta=True,
                           pesan="Halaman yang kamu cari nggak ada."), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    alamat = "http://127.0.0.1:%d" % port
    print("\n  Aroha jalan di %s" % alamat)
    print("  Tekan CTRL+C untuk berhenti.\n")
    if not os.environ.get("AROHA_NO_BROWSER"):
        threading.Timer(1.2, lambda: webbrowser.open(alamat)).start()
    app.run(host="127.0.0.1", port=port, debug=False)
