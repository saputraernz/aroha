"""
MESIN INFERENSI
Forward chaining + Certainty Factor

Alur:
1. Fakta awal  : jawaban Likert 1-5 tiap gejala + data konteks hubungan.
2. Modul A     : (gejala G, tentang diri responden) rule Rxx menyala bila skor >= ambang.
                 Ambang bawaan = 1, artinya semua jawaban ikut dihitung. Aturan penguat memakai ambang_penguat (bawaan 4).
                 CF gejala = CF pakar x CF user.
                 CF kategori digabung berurutan: CF_baru = CF_lama + CF_gejala x (1 - CF_lama).
3. Penentuan dominan (RT01-RT05 untuk pengguna, RTP01-RTP05 untuk pasangan):
                 RT01: semua CF = 0                                        -> belum ada love language dominan
                 RT02: CF tertinggi > 0 dan selisih dengan peringkat 2 > batas -> CF tertinggi dominan
                 RT03: selisih <= batas dan total skor Likert Lx >= Ly       -> Lx (CF tertinggi) dominan
                 RT04: selisih <= batas dan total skor Likert Ly > Lx        -> Ly dominan
                 RT05: kelima kategori selisihnya <= batas                   -> tidak dapat disimpulkan
4. Modul A2    : (gejala P, persepsi responden tentang pasangan) rule RPxx, dihitung sama seperti Modul A.
5. RB01-RB04   : IF dominan = kategori AND indikator komunikasi skor >= ambang_penguat
                 THEN kesimpulan penguat, CF = min(CF dominan, CF gejala K) x CF rule.
6. Modul B     : CF komunikasi = rata-rata (CF pakar x CF user) semua gejala K.
                 RB05/RB06/RB07 -> Tinggi/Sedang/Rendah.
7. Modul C     : RC01 (sama) / RC02 (beda), CF = CF rule x min(CF dominan, CF dominan pasangan).
                 RC03: salah satu belum dapat disimpulkan.
8. Modul D     : RD01 (LDR + chat rendah), RD02 (durasi < minimal).
9. Modul E     : RE01-RE05 sesuai dominan (+ saran LDR), RE06 bila komunikasi belum Tinggi.
"""
from database import get_params

EPS = 1e-12


def load_basis(con):
    """Muat seluruh basis pengetahuan dari database."""
    # Parameter tambahan untuk database lama (ditambahkan otomatis kalau belum ada)
    if not con.execute("SELECT 1 FROM parameter WHERE nama = 'selisih_dominan'").fetchone():
        con.execute("INSERT INTO parameter (nama, nilai, keterangan) VALUES ('selisih_dominan', 0.05, "
                    "'RT03/RT04: bila selisih CF dengan CF tertinggi <= nilai ini, dominan dipilih dari total skor Likert. "
                    "RT05: bila kelima kategori masuk, hasil tidak dapat disimpulkan.')")
        con.commit()
    if not con.execute("SELECT 1 FROM parameter WHERE nama = 'ambang_penguat'").fetchone():
        con.execute("INSERT INTO parameter (nama, nilai, keterangan) VALUES ('ambang_penguat', 4, "
                    "'Aturan penguat RB: indikator komunikasi dianggap terpenuhi bila skor Likert >= nilai ini.')")
        con.commit()

    kategori = [dict(r) for r in con.execute("SELECT * FROM kategori ORDER BY urutan")]
    gejala = [dict(r) for r in con.execute(
        "SELECT g.* FROM gejala g JOIN kategori k ON k.kode = g.kategori_kode "
        "ORDER BY k.urutan, g.subjek, g.urutan, g.kode")]
    likert = {int(r["skor"]): {"cf": float(r["cf_user"]), "ket": r["keterangan"]}
              for r in con.execute("SELECT * FROM konversi_likert ORDER BY skor")}
    lain = {r["kode"]: dict(r) for r in con.execute("SELECT * FROM aturan_lain")}
    rek = {r["kategori_kode"]: dict(r) for r in con.execute("SELECT * FROM rekomendasi")}
    return {
        "kategori": kategori,
        "gejala": gejala,
        "likert": likert,
        "param": get_params(con),
        "penguat": [dict(r) for r in con.execute("SELECT * FROM aturan_penguat ORDER BY kode")],
        "lain": lain,
        "rek": rek,
    }


def kode_rule(g):
    """Kode rule untuk sebuah gejala: G01 -> R01, P01 -> RP01."""
    return ("RP" if g["subjek"] == "pasangan" else "R") + g["kode"][1:]


def urutan_kuesioner(basis):
    """Urutan butir: gejala diri (diselang-seling antarkategori), gejala pasangan (diselang-seling), lalu komunikasi."""
    diri, pasangan, kom = {}, {}, []
    for g in basis["gejala"]:
        if g["kategori_kode"] == "KOM":
            kom.append(g)
        elif g["subjek"] == "pasangan":
            pasangan.setdefault(g["kategori_kode"], []).append(g)
        else:
            diri.setdefault(g["kategori_kode"], []).append(g)

    def selang(per):
        out = []
        maks = max((len(v) for v in per.values()), default=0)
        for i in range(maks):
            for lst in per.values():
                if i < len(lst):
                    out.append(lst[i])
        return out

    return selang(diri) + selang(pasangan) + kom


def hitung_kategori(basis, jawaban, subjek, menyala):
    """Hitung CF per kategori love language untuk satu subjek ('diri' atau 'pasangan')."""
    ambang = basis["param"].get("ambang", 4)
    hasil = []
    for k in basis["kategori"]:
        if k["jenis"] != "love_language":
            continue
        cf = 0.0
        n = total = cnt = 0
        langkah = []
        for g in basis["gejala"]:
            if g["kategori_kode"] != k["kode"] or g["subjek"] != subjek:
                continue
            s = int(jawaban.get(g["kode"], 0))
            cu = basis["likert"].get(s, {}).get("cf", 0.0)
            cp = float(g["cf_pakar"])
            on = s >= ambang
            cg = cp * cu if on else 0.0
            lama = cf
            cf = lama + cg * (1 - lama)
            rule = kode_rule(g)
            if on:
                n += 1
                menyala.append(rule)
            total += s
            cnt += 1
            langkah.append({
                "gejala": g["kode"], "rule": rule, "pernyataan": g["pernyataan"],
                "skor": s, "cf_user": cu, "cf_pakar": cp, "menyala": on,
                "cf_gejala": cg, "cf_lama": lama, "cf_baru": cf,
            })
        avg = total / cnt if cnt else 0
        hasil.append({
            "kode": k["kode"], "nama": k["nama"], "nama_indo": k["nama_indo"], "deskripsi": k["deskripsi"],
            "cf": cf, "n": n, "jumlah": cnt, "avg": avg, "total": total, "skor": cf + avg / 1000, "langkah": langkah,
        })

    # Penentuan love language dominan (lihat RT01-RT05 di atas)
    pre = "RTP" if subjek == "pasangan" else "RT"
    selisih = float(basis["param"].get("selisih_dominan", 0.05))
    peringkat = sorted(hasil, key=lambda p: (-p["cf"], -p["total"]))
    top = peringkat[0]["cf"] if peringkat else 0.0
    calon, sisa = [], []
    for p in peringkat:
        (calon if top > 0 and top - p["cf"] <= selisih + EPS else sisa).append(p)
    # Di antara kategori yang CF-nya beda tipis, urutan ditentukan oleh total skor Likert
    calon.sort(key=lambda p: (-p["total"], -p["cf"]))
    peringkat = calon + sisa

    dset = []
    if top <= 0:
        status = "kosong"
        menyala.append(pre + "01")
    elif len(calon) >= len(peringkat):
        status = "seimbang"
        menyala.append(pre + "05")
    else:
        dset = [calon[0]]
        if len(calon) == 1:
            status = "tunggal"
            menyala.append(pre + "02")
        else:
            status = "likert"
            menyala.append(pre + ("03" if calon[0]["cf"] >= top - EPS else "04"))

    set_kode = [p["kode"] for p in dset]
    dom = dset[0] if dset else None
    kedua = None
    if dset:
        for p in peringkat:
            if p["kode"] not in set_kode and p["cf"] > 0:
                kedua = p
                break
    return {
        "kategori": hasil,
        "peringkat": [p["kode"] for p in peringkat],
        "dominan": dom,
        "dominan_set": set_kode,
        "status": status,
        "kedua": kedua,
        "seri": bool(dom and kedua and abs(peringkat[0]["skor"] - peringkat[1]["skor"]) < EPS),
        "ada_gejala": sum(h["jumlah"] for h in hasil) > 0,
    }


def inferensi(basis, jawaban, konteks):
    """
    Jalankan inferensi.
    jawaban : dict kode_gejala -> skor (1-5)
    konteks : dict status, ldr, durasi (int|None), chat, nama
    """
    P = basis["param"]
    ambang = P.get("ambang", 4)
    kat_nama = {k["kode"]: k["nama"] for k in basis["kategori"]}
    menyala = []

    # ---------- Modul A (diri) ----------
    A = hitung_kategori(basis, jawaban, "diri", menyala)
    dominan, kedua, set_a = A["dominan"], A["kedua"], A["dominan_set"]
    cf_a = {k["kode"]: k["cf"] for k in A["kategori"]}

    # ---------- Modul A2 (persepsi tentang pasangan) ----------
    A2 = hitung_kategori(basis, jawaban, "pasangan", menyala)
    persepsi, set_b = A2["dominan"], A2["dominan_set"]

    # ---------- Modul B ----------
    k_items = {}
    for g in basis["gejala"]:
        if g["kategori_kode"] != "KOM":
            continue
        s = int(jawaban.get(g["kode"], 0))
        cu = basis["likert"].get(s, {}).get("cf", 0.0)
        cp = float(g["cf_pakar"])
        k_items[g["kode"]] = {
            "gejala": g["kode"], "pernyataan": g["pernyataan"], "skor": s,
            "cf_user": cu, "cf_pakar": cp, "cf_gejala": cp * cu, "menyala": s >= P.get("ambang_penguat", 4),
        }
    kcf = sum(x["cf_gejala"] for x in k_items.values()) / len(k_items) if k_items else 0.0
    if kcf >= P.get("batas_tinggi", 0.6):
        kelas = "Tinggi"
    elif kcf >= P.get("batas_sedang", 0.4):
        kelas = "Sedang"
    else:
        kelas = "Rendah"
    k_rule = {"Tinggi": "RB05", "Sedang": "RB06", "Rendah": "RB07"}[kelas]
    menyala.append(k_rule)

    # ---------- RB01-RB04 (aturan penguat) ----------
    penguat = []
    for r in basis["penguat"]:
        if r["kategori_kode"] not in set_a:
            continue
        kk = k_items.get(r["gejala_kode"])
        if not kk or not kk["menyala"]:
            continue
        cf_dom = cf_a[r["kategori_kode"]]
        cf_hasil = min(cf_dom, kk["cf_gejala"]) * float(r["cf_rule"])
        penguat.append({
            "kode": r["kode"], "kesimpulan": r["kesimpulan"], "penjelasan": r["penjelasan"], "cf_dominan": cf_dom,
            "gejala": r["gejala_kode"], "cf_rule": float(r["cf_rule"]), "cf_gejala_k": kk["cf_gejala"], "cf_hasil": cf_hasil,
        })
        menyala.append(r["kode"])

    # ---------- Modul C ----------
    def nama(kode):
        return [kat_nama.get(x, x) for x in kode]

    kecocokan = None
    if set_a and set_b:
        sama_kode = [x for x in set_a if x in set_b]
        sama = bool(sama_kode)
        r = basis["lain"]["RC01" if sama else "RC02"]
        cf_rule = float(r["cf_rule"])
        kecocokan = {
            "kode": r["kode"], "kesimpulan": r["kesimpulan"], "teks": r["teks"], "sama": sama,
            "pengguna_nama": nama(set_a), "pasangan_nama": " & ".join(nama(set_b)), "pasangan_list": nama(set_b),
            "sama_nama": nama(sama_kode),
            "cf_rule": cf_rule, "cf_pengguna": dominan["cf"], "cf_persepsi": persepsi["cf"],
            "cf_hasil": cf_rule * min(dominan["cf"], persepsi["cf"]),
            "kedua_cocok": False,
        }
        menyala.append(r["kode"])
    else:
        menyala.append("RC03")

    # ---------- Modul D ----------
    catatan = []
    if konteks.get("ldr") == "ya" and konteks.get("chat") == "rendah":
        catatan.append({"kode": "RD01", "teks": basis["lain"]["RD01"]["teks"]})
        menyala.append("RD01")
    if konteks.get("durasi") is not None and konteks["durasi"] < P.get("durasi_minimal", 12):
        catatan.append({"kode": "RD02", "teks": basis["lain"]["RD02"]["teks"]})
        menyala.append("RD02")

    # ---------- Modul E ----------
    saran = []
    for kode_dom in set_a:
        r = basis["rek"].get(kode_dom)
        if not r:
            continue
        nm = kat_nama.get(kode_dom, kode_dom)
        saran.append({"kode": r["kode_rule"], "judul": "Saran untuk " + nm, "teks": r["saran_umum"]})
        if konteks.get("ldr") == "ya":
            saran.append({"kode": r["kode_rule"], "judul": "Tambahan karena LDR (" + nm + ")", "teks": r["saran_ldr"]})
        menyala.append(r["kode_rule"])
    if kelas != "Tinggi":
        saran.append({"kode": "RE06", "judul": "Kualitas komunikasi masih bisa ditingkatkan",
                      "teks": basis["lain"]["RE06"]["teks"]})
        menyala.append("RE06")

    return {
        "kategori": A["kategori"],
        "peringkat": A["peringkat"],
        "dominan": dominan["kode"] if dominan else None,
        "dominan_set": set_a,
        "status": A["status"],
        "kedua": kedua["kode"] if kedua else None,
        "seri": A["seri"],
        "persepsi": {
            "ada": A2["ada_gejala"],
            "kategori": A2["kategori"],
            "peringkat": A2["peringkat"],
            "dominan": persepsi["kode"] if persepsi else None,
            "dominan_set": set_b,
            "status": A2["status"],
            "cf": persepsi["cf"] if persepsi else 0.0,
        },
        "komunikasi": {"items": list(k_items.values()), "cf": kcf, "kelas": kelas, "rule": k_rule,
                       "teks": basis["lain"].get(k_rule, {}).get("teks", "")},
        "penguat": penguat,
        "kecocokan": kecocokan,
        "catatan": catatan,
        "saran": saran,
        "rule_menyala": menyala,
        "parameter": {
            "ambang": ambang,
            "batas_tinggi": P.get("batas_tinggi", 0.6),
            "batas_sedang": P.get("batas_sedang", 0.4),
            "selisih": float(P.get("selisih_dominan", 0.05)),
        },
        "konteks": konteks,
    }
