import io
import math
from datetime import datetime
from functools import wraps

import pandas as pd
from flask import Blueprint, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.database import Alternatif, HasilWP, Kriteria, Penilaian, SkalaPenilaian, db

wp_bp = Blueprint("wp", __name__)


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                flash("Anda tidak memiliki hak akses untuk tindakan ini.", "danger")
                return redirect("/")
            return f(*args, **kwargs)
        return wrapper
    return decorator


def ensure_default_skala(kriteria: Kriteria):
    existing = {s.nilai_angka for s in kriteria.skala_list}
    defaults = {
        1: "Sangat Rendah / Sangat Murah / Sangat Dekat",
        2: "Rendah / Murah / Dekat",
        3: "Cukup / Standar",
        4: "Tinggi / Baik",
        5: "Sangat Tinggi / Sangat Baik",
    }
    for n, ket in defaults.items():
        if n not in existing:
            db.session.add(SkalaPenilaian(id_kriteria=kriteria.id_kriteria, nilai_angka=n, keterangan=ket))


@wp_bp.route("/kriteria", methods=["GET", "POST"])
@login_required
def kriteria():
    if request.method == "POST":
        if current_user.role != "admin":
            flash("Hanya Admin yang dapat mengubah kriteria.", "danger")
            return redirect(url_for("wp.kriteria"))

        kode = request.form.get("kode_kriteria", "").strip().upper()
        nama = request.form.get("nama_kriteria", "").strip()
        jenis = request.form.get("jenis", "benefit").strip().lower()
        bobot = float(request.form.get("bobot", 1) or 1)
        justifikasi = request.form.get("justifikasi", "").strip()

        if not kode or not nama:
            flash("Kode dan nama kriteria wajib diisi.", "danger")
            return redirect(url_for("wp.kriteria"))

        if Kriteria.query.filter_by(kode_kriteria=kode).first():
            flash(f"Kriteria {kode} sudah ada.", "warning")
            return redirect(url_for("wp.kriteria"))

        k = Kriteria(kode_kriteria=kode, nama_kriteria=nama, jenis=jenis, bobot=bobot, justifikasi=justifikasi)
        db.session.add(k)
        db.session.flush()
        for n in range(1, 6):
            ket = request.form.get(f"skala_{n}", "").strip() or f"Skala {n}"
            db.session.add(SkalaPenilaian(id_kriteria=k.id_kriteria, nilai_angka=n, keterangan=ket))
        db.session.commit()
        flash(f"Kriteria {kode} — {nama} berhasil ditambahkan.", "success")
        return redirect(url_for("wp.kriteria"))

    daftar = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    total_bobot = sum(k.bobot for k in daftar) or 1.0
    return render_template("kriteria.html", kriteria_list=daftar, total_bobot=total_bobot)


@wp_bp.route("/kriteria/edit/<int:id_kriteria>", methods=["POST"])
@login_required
@role_required("admin")
def edit_kriteria(id_kriteria):
    k = db.session.get(Kriteria, id_kriteria)
    if not k:
        flash("Kriteria tidak ditemukan.", "danger")
        return redirect(url_for("wp.kriteria"))
    k.nama_kriteria = request.form.get("nama_kriteria", k.nama_kriteria).strip()
    k.jenis = request.form.get("jenis", k.jenis).strip().lower()
    k.bobot = float(request.form.get("bobot", k.bobot) or k.bobot)
    k.justifikasi = request.form.get("justifikasi", k.justifikasi or "").strip()
    db.session.commit()
    flash(f"Kriteria {k.kode_kriteria} berhasil diperbarui.", "success")
    return redirect(url_for("wp.kriteria"))


@wp_bp.route("/kriteria/hapus/<int:id_kriteria>", methods=["POST"])
@login_required
@role_required("admin")
def hapus_kriteria(id_kriteria):
    k = db.session.get(Kriteria, id_kriteria)
    if k:
        Penilaian.query.filter_by(id_kriteria=k.id_kriteria).delete()
        db.session.delete(k)
        db.session.commit()
        flash(f"Kriteria {k.kode_kriteria} dihapus.", "success")
    return redirect(url_for("wp.kriteria"))


@wp_bp.route("/supplier", methods=["GET", "POST"])
@login_required
def supplier():
    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    for k in kriteria_list:
        ensure_default_skala(k)
    db.session.commit()

    if request.method == "POST":
        if current_user.role not in ("admin", "penilai"):
            flash("Hanya Admin atau Penilai yang dapat menambah supplier.", "danger")
            return redirect(url_for("wp.supplier"))

        kode = request.form.get("kode_alternatif", "").strip().upper()
        nama = request.form.get("nama_supplier", "").strip()
        kategori = request.form.get("kategori_bahan", "").strip()
        sumber = request.form.get("sumber_umkm", "").strip()
        keputusan = request.form.get("keputusan_manual", "").strip() or None

        if not kode or not nama:
            flash("Kode dan Nama Supplier wajib diisi.", "danger")
            return redirect(url_for("wp.supplier"))

        alt = Alternatif.query.filter_by(kode_alternatif=kode).first()
        if alt:
            alt.nama_supplier = nama
            alt.kategori_bahan = kategori
            alt.sumber_umkm = sumber
            alt.keputusan_manual = keputusan
            Penilaian.query.filter_by(id_alternatif=alt.id_alternatif).delete()
        else:
            alt = Alternatif(
                kode_alternatif=kode,
                nama_supplier=nama,
                kategori_bahan=kategori,
                sumber_umkm=sumber,
                keputusan_manual=keputusan,
            )
            db.session.add(alt)
            db.session.flush()

        for k in kriteria_list:
            val = int(request.form.get(f"nilai_{k.id_kriteria}", 3) or 3)
            val = max(1, min(5, val))
            skala = SkalaPenilaian.query.filter_by(id_kriteria=k.id_kriteria, nilai_angka=val).first()
            if skala:
                db.session.add(Penilaian(id_alternatif=alt.id_alternatif, id_kriteria=k.id_kriteria, id_skala=skala.id_skala))

        db.session.commit()
        flash(f"Supplier {kode} — {nama} berhasil disimpan.", "success")
        return redirect(url_for("wp.supplier"))

    alt_list = Alternatif.query.order_by(Alternatif.kode_alternatif.asc()).all()
    nilai_map = {}
    for a in alt_list:
        nilai_map[a.id_alternatif] = {p.id_kriteria: p.skala.nilai_angka for p in a.penilaian_list if p.skala}

    return render_template("supplier.html", kriteria_list=kriteria_list, alt_list=alt_list, nilai_map=nilai_map)


@wp_bp.route("/supplier/template-csv")
@login_required
def template_csv():
    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    cols = ["kode_alternatif", "nama_supplier", "kategori_bahan", "sumber_umkm", "keputusan_manual"] + [
        k.kode_kriteria for k in kriteria_list
    ]
    buf = io.StringIO()
    buf.write(",".join(cols) + "\n")
    out = io.BytesIO(buf.getvalue().encode("utf-8"))
    return send_file(out, mimetype="text/csv", as_attachment=True, download_name="template_supplier_umkm.csv")


@wp_bp.route("/supplier/import", methods=["POST"])
@login_required
@role_required("admin", "penilai")
def import_supplier():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Pilih file CSV atau Excel terlebih dahulu.", "danger")
        return redirect(url_for("wp.supplier"))

    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    if not kriteria_list:
        flash("Tambahkan kriteria (C1-C5) terlebih dahulu sebelum mengimpor data.", "warning")
        return redirect(url_for("wp.kriteria"))

    for k in kriteria_list:
        ensure_default_skala(k)
    db.session.commit()

    fname = file.filename.lower()
    try:
        if fname.endswith(".xlsx") or fname.endswith(".xls"):
            df = pd.read_excel(file)
        else:
            df = pd.read_csv(file, encoding="utf-8-sig")
    except Exception as e:
        flash(f"Gagal membaca file: {e}", "danger")
        return redirect(url_for("wp.supplier"))

    df.columns = [str(c).strip() for c in df.columns]
    skala_lookup = {
        (s.id_kriteria, s.nilai_angka): s.id_skala
        for s in SkalaPenilaian.query.all()
    }

    added = 0
    for _, row in df.iterrows():
        kode = str(row.get("kode_alternatif", row.get("kode", ""))).strip()
        nama = str(row.get("nama_supplier", "")).strip()
        if not kode or kode.lower() == "nan" or not nama or nama.lower() == "nan":
            continue

        kategori = str(row.get("kategori_bahan", row.get("bahan", ""))).strip()
        if kategori.lower() == "nan":
            kategori = ""
        sumber = str(row.get("sumber_umkm", "")).strip()
        if sumber.lower() == "nan":
            sumber = ""
        keputusan = str(row.get("keputusan_manual", "")).strip()
        if not keputusan or keputusan.lower() == "nan":
            keputusan = None

        alt = Alternatif.query.filter_by(kode_alternatif=kode).first()
        if alt:
            alt.nama_supplier = nama
            alt.kategori_bahan = kategori
            alt.sumber_umkm = sumber
            alt.keputusan_manual = keputusan
            Penilaian.query.filter_by(id_alternatif=alt.id_alternatif).delete()
        else:
            alt = Alternatif(
                kode_alternatif=kode,
                nama_supplier=nama,
                kategori_bahan=kategori,
                sumber_umkm=sumber,
                keputusan_manual=keputusan,
            )
            db.session.add(alt)
            db.session.flush()
            added += 1

        for k in kriteria_list:
            raw_val = row.get(k.kode_kriteria, 3)
            try:
                val = int(round(float(raw_val)))
            except Exception:
                val = 3
            val = max(1, min(5, val))
            id_skala = skala_lookup.get((k.id_kriteria, val))
            if id_skala:
                db.session.add(Penilaian(id_alternatif=alt.id_alternatif, id_kriteria=k.id_kriteria, id_skala=id_skala))

    db.session.commit()
    flash(f"Berhasil mengimpor {added} data supplier baru (total sekarang: {Alternatif.query.count()}).", "success")
    return redirect(url_for("wp.supplier"))


@wp_bp.route("/supplier/hapus/<int:id_alternatif>", methods=["POST"])
@login_required
@role_required("admin", "penilai")
def hapus_supplier(id_alternatif):
    alt = db.session.get(Alternatif, id_alternatif)
    if alt:
        HasilWP.query.filter_by(id_alternatif=alt.id_alternatif).delete()
        Penilaian.query.filter_by(id_alternatif=alt.id_alternatif).delete()
        db.session.delete(alt)
        db.session.commit()
        flash(f"Supplier {alt.kode_alternatif} dihapus.", "success")
    return redirect(url_for("wp.supplier"))


@wp_bp.route("/supplier/hapus-semua", methods=["POST"])
@login_required
@role_required("admin")
def hapus_semua_supplier():
    HasilWP.query.delete()
    Penilaian.query.delete()
    Alternatif.query.delete()
    db.session.commit()
    flash("Seluruh data supplier berhasil dikosongkan.", "success")
    return redirect(url_for("wp.supplier"))


@wp_bp.route("/hitung-wp", methods=["GET", "POST"])
@login_required
def hitung_wp():
    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    if request.method == "POST":
        skema = request.form.get("skema_kelas", "3")
        alt_list = Alternatif.query.order_by(Alternatif.kode_alternatif.asc()).all()

        if not kriteria_list or not alt_list:
            flash("Pastikan kriteria dan data supplier sudah terisi.", "warning")
            return redirect(url_for("wp.hitung_wp"))

        total_w = sum(k.bobot for k in kriteria_list) or 1.0
        bobot_norm = {
            k.id_kriteria: (k.bobot / total_w) * (-1.0 if k.jenis.lower() == "cost" else 1.0)
            for k in kriteria_list
        }

        s_rows = []
        for a in alt_list:
            n_map = {p.id_kriteria: p.skala.nilai_angka for p in a.penilaian_list if p.skala}
            s_val = 1.0
            for k in kriteria_list:
                x = float(n_map.get(k.id_kriteria, 3))
                s_val *= math.pow(max(x, 1e-6), bobot_norm[k.id_kriteria])
            s_rows.append((a, s_val))

        total_s = sum(s for _, s in s_rows) or 1.0
        v_rows = [(a, s, s / total_s) for a, s in s_rows]
        v_rows.sort(key=lambda x: (-x[2], x[0].kode_alternatif))

        avg_v = sum(v for _, _, v in v_rows) / len(v_rows)
        n_total = len(v_rows)

        HasilWP.query.delete()
        for rank, (a, s_val, v_val) in enumerate(v_rows, start=1):
            if skema == "2":
                label = "Layak" if v_val >= avg_v else "Tidak Layak"
            else:
                if rank <= math.ceil(n_total / 3):
                    label = "Prioritas"
                elif rank <= math.ceil(2 * n_total / 3):
                    label = "Cadangan"
                else:
                    label = "Tidak Direkomendasikan"

            db.session.add(
                HasilWP(
                    id_alternatif=a.id_alternatif,
                    vektor_s=round(s_val, 6),
                    vektor_v=round(v_val, 6),
                    peringkat=rank,
                    label_wp=label,
                    tanggal_hitung=datetime.utcnow(),
                )
            )
        db.session.commit()
        flash(f"Perhitungan WP selesai untuk {n_total} supplier ({skema} kelas).", "success")
        return redirect(url_for("wp.hitung_wp"))

    hasil_list = HasilWP.query.order_by(HasilWP.peringkat.asc()).all()
    return render_template("hitung_wp.html", hasil_list=hasil_list, kriteria_list=kriteria_list)


@wp_bp.route("/laporan")
@login_required
def laporan():
    hasil_list = HasilWP.query.order_by(HasilWP.peringkat.asc()).all()
    return render_template("laporan.html", hasil_list=hasil_list)


@wp_bp.route("/laporan/export-excel")
@login_required
def export_excel():
    hasil_list = HasilWP.query.order_by(HasilWP.peringkat.asc()).all()
    wb = Workbook()
    ws = wb.active
    ws.title = "Peringkat Supplier WP"
    ws.append(["Peringkat", "Kode", "Nama Supplier", "Kategori Bahan", "Sumber UMKM", "Vektor S", "Vektor V", "Label WP", "Keputusan Manual"])
    for h in hasil_list:
        a = h.alternatif
        ws.append([
            h.peringkat,
            a.kode_alternatif,
            a.nama_supplier,
            a.kategori_bahan or "-",
            a.sumber_umkm or "-",
            h.vektor_s,
            h.vektor_v,
            h.label_wp,
            a.keputusan_manual or "-",
        ])
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return send_file(
        out,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="laporan_peringkat_supplier_wp.xlsx",
    )


@wp_bp.route("/laporan/export-pdf")
@login_required
def export_pdf():
    hasil_list = HasilWP.query.order_by(HasilWP.peringkat.asc()).all()
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("Laporan Peringkat Pemilihan Supplier Bahan Baku UMKM (Metode Weighted Product)", styles["Title"]),
        Spacer(1, 10),
    ]
    data = [["Rank", "Kode", "Nama Supplier", "Bahan", "Vektor S", "Vektor V", "Label WP", "Keputusan Manual"]]
    for h in hasil_list:
        a = h.alternatif
        data.append([
            str(h.peringkat),
            a.kode_alternatif,
            (a.nama_supplier or "")[:36],
            (a.kategori_bahan or "-")[:26],
            f"{h.vektor_s:.6f}",
            f"{h.vektor_v:.6f}",
            h.label_wp,
            a.keputusan_manual or "-",
        ])
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(table)
    doc.build(elements)
    out.seek(0)
    return send_file(out, mimetype="application/pdf", as_attachment=True, download_name="laporan_peringkat_supplier_wp.pdf")
