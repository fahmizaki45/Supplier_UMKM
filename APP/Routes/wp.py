# Modul SPK Weighted Product - Ahmad Ainur Rafi
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.models.database import db, Kriteria, SkalaPenilaian, Penilaian
from app.routes.auth import role_required

wp_bp = Blueprint("wp", __name__)


@wp_bp.route("/kriteria", methods=["GET", "POST"])
@login_required
@role_required("admin")
def list_kriteria():
    if request.method == "POST":
        kode = request.form.get("kode_kriteria", "").strip().upper()
        nama = request.form.get("nama_kriteria", "").strip()
        jenis = request.form.get("jenis", "benefit").strip().lower()
        bobot = float(request.form.get("bobot", 1))
        justifikasi = request.form.get("justifikasi", "").strip()

        if Kriteria.query.filter_by(kode_kriteria=kode).first():
            flash(f"Kode kriteria {kode} sudah ada.", "danger")
            return redirect(url_for("wp.list_kriteria"))

        kriteria_baru = Kriteria(
            kode_kriteria=kode,
            nama_kriteria=nama,
            jenis=jenis,
            bobot=bobot,
            justifikasi=justifikasi,
        )
        db.session.add(kriteria_baru)
        db.session.flush()

        label_default = [
            (1, "Sangat Kurang / Sangat Rendah"),
            (2, "Kurang / Rendah"),
            (3, "Cukup / Sedang"),
            (4, "Baik / Tinggi"),
            (5, "Sangat Baik / Sangat Tinggi"),
        ]
        for angka, ket in label_default:
            db.session.add(
                SkalaPenilaian(
                    id_kriteria=kriteria_baru.id_kriteria,
                    nilai_angka=angka,
                    keterangan=ket,
                )
            )
        db.session.commit()
        flash(f"Kriteria {kode} — {nama} berhasil ditambahkan beserta skala 1–5.", "success")
        return redirect(url_for("wp.list_kriteria"))

    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    total_bobot = sum(k.bobot for k in kriteria_list) or 1.0
    return render_template(
        "kriteria.html",
        kriteria_list=kriteria_list,
        total_bobot=total_bobot,
    )


@wp_bp.route("/kriteria/<int:id_kriteria>/edit", methods=["POST"])
@login_required
@role_required("admin")
def edit_kriteria(id_kriteria):
    kriteria = db.get_or_404(Kriteria, id_kriteria)
    kriteria.nama_kriteria = request.form.get("nama_kriteria", kriteria.nama_kriteria).strip()
    kriteria.jenis = request.form.get("jenis", kriteria.jenis).strip().lower()
    kriteria.bobot = float(request.form.get("bobot", kriteria.bobot))
    kriteria.justifikasi = request.form.get("justifikasi", "").strip()
    db.session.commit()
    flash(f"Kriteria {kriteria.kode_kriteria} berhasil diperbarui.", "success")
    return redirect(url_for("wp.list_kriteria"))


@wp_bp.route("/kriteria/<int:id_kriteria>/skala", methods=["POST"])
@login_required
@role_required("admin")
def edit_skala(id_kriteria):
    kriteria = db.get_or_404(Kriteria, id_kriteria)
    for skala in kriteria.skala_list:
        ket_baru = request.form.get(f"skala_{skala.nilai_angka}", "").strip()
        if ket_baru:
            skala.keterangan = ket_baru
    db.session.commit()
    flash(f"Kamus skala 1–5 untuk {kriteria.kode_kriteria} berhasil disimpan.", "success")
    return redirect(url_for("wp.list_kriteria"))


@wp_bp.route("/kriteria/<int:id_kriteria>/hapus", methods=["POST"])
@login_required
@role_required("admin")
def hapus_kriteria(id_kriteria):
    kriteria = db.get_or_404(Kriteria, id_kriteria)
    Penilaian.query.filter_by(id_kriteria=id_kriteria).delete()
    db.session.delete(kriteria)
    db.session.commit()
    flash(f"Kriteria {kriteria.kode_kriteria} berhasil dihapus.", "warning")
    return redirect(url_for("wp.list_kriteria"))