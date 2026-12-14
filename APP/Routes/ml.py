import json
from datetime import datetime

import numpy as np
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from app.models.database import Alternatif, HasilWP, Kriteria, RiwayatPrediksi, db

ml_bp = Blueprint("ml", __name__)

ML_STATE = {
    "trained": False,
    "random_state": 42,
    "feature_codes": [],
    "active_model": None,
    "active_model_name": "-",
    "n_samples": 0,
    "summary_rows": [],
    "details": [],
    "validasi_rows": [],
    "validasi_acc": 0.0,
}


def _normalize_label(lbl: str) -> str:
    s = (lbl or "").strip().lower()
    mapping = {
        "layak": "prioritas",
        "dipertimbangkan": "cadangan",
        "tidak layak": "tidak direkomendasikan",
    }
    return mapping.get(s, s)


def _build_dataset():
    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    hasil_list = HasilWP.query.order_by(HasilWP.peringkat.asc()).all()
    X, y, alts, labels_wp = [], [], [], []
    for h in hasil_list:
        a = h.alternatif
        n_map = {p.id_kriteria: p.skala.nilai_angka for p in a.penilaian_list if p.skala}
        row = [float(n_map.get(k.id_kriteria, 3)) for k in kriteria_list]
        X.append(row)
        y.append(h.label_wp)
        alts.append(a)
        labels_wp.append(h.label_wp)
    return kriteria_list, np.array(X), np.array(y), alts, labels_wp


@ml_bp.route("/ml/training", methods=["GET", "POST"])
@login_required
def training():
    if request.method == "POST":
        if current_user.role not in ("admin", "penilai"):
            flash("Hanya Admin atau Penilai yang dapat melatih model ML.", "danger")
            return redirect(url_for("ml.training"))

        try:
            rs = int(request.form.get("random_state", 42) or 42)
        except ValueError:
            rs = 42

        kriteria_list, X, y, alts, labels_wp = _build_dataset()
        if len(X) < 10 or len(set(y)) < 2:
            flash("Jalankan Hitung WP terlebih dahulu dengan minimal 10 supplier dan minimal 2 kelas label.", "warning")
            return redirect(url_for("wp.hitung_wp"))

        classes = sorted(list(set(y)))
        summary_rows = []
        details = []
        best_model = None
        best_name = ""
        best_acc = -1.0

        for split_label, test_size in [("70:30", 0.30), ("80:20", 0.20)]:
            try:
                X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=test_size, random_state=rs, stratify=y)
            except ValueError:
                X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=test_size, random_state=rs)

            models = [
                ("Backpropagation (MLP)", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=1000, random_state=rs))),
                ("Decision Tree", DecisionTreeClassifier(max_depth=6, random_state=rs)),
            ]

            for m_name, clf in models:
                clf.fit(X_tr, y_tr)
                y_pred = clf.predict(X_te)
                acc = accuracy_score(y_te, y_pred) * 100.0
                p_arr, r_arr, f_arr, _ = precision_recall_fscore_support(y_te, y_pred, labels=classes, zero_division=0)
                cm = confusion_matrix(y_te, y_pred, labels=classes).tolist()

                p_macro = float(np.mean(p_arr) * 100.0)
                r_macro = float(np.mean(r_arr) * 100.0)
                f_macro = float(np.mean(f_arr) * 100.0)

                summary_rows.append({
                    "model": m_name,
                    "split": split_label,
                    "train_test": f"{len(X_tr)} / {len(X_te)}",
                    "acc": round(acc, 2),
                    "precision": round(p_macro, 2),
                    "recall": round(r_macro, 2),
                    "f1": round(f_macro, 2),
                })

                per_class = [
                    {
                        "kelas": classes[i],
                        "precision": round(float(p_arr[i] * 100.0), 2),
                        "recall": round(float(r_arr[i] * 100.0), 2),
                        "f1": round(float(f_arr[i] * 100.0), 2),
                    }
                    for i in range(len(classes))
                ]

                details.append({
                    "title": f"{m_name} — Split {split_label}",
                    "classes": classes,
                    "cm": cm,
                    "per_class": per_class,
                })

                if acc > best_acc:
                    best_acc = acc
                    best_model = clf
                    best_name = f"{m_name} ({split_label})"

        # Validasi terhadap keputusan manual narasumber
        all_preds = best_model.predict(X)
        validasi_rows = []
        cocok_count = 0
        for a, l_wp, p_ml in zip(alts, labels_wp, all_preds):
            if a.keputusan_manual and a.keputusan_manual.strip():
                km = a.keputusan_manual.strip()
                is_match = (p_ml.strip().lower() == km.lower()) or (_normalize_label(p_ml) == _normalize_label(km))
                if is_match:
                    cocok_count += 1
                validasi_rows.append({
                    "kode": a.kode_alternatif,
                    "nama": a.nama_supplier,
                    "label_wp": l_wp,
                    "pred_ml": p_ml,
                    "manual": km,
                    "cocok": is_match,
                })

        validasi_acc = round((cocok_count / len(validasi_rows) * 100.0), 1) if validasi_rows else 0.0

        ML_STATE.update({
            "trained": True,
            "random_state": rs,
            "feature_codes": [k.kode_kriteria for k in kriteria_list],
            "active_model": best_model,
            "active_model_name": best_name,
            "n_samples": len(X),
            "summary_rows": summary_rows,
            "details": details,
            "validasi_rows": validasi_rows,
            "validasi_acc": validasi_acc,
        })

        flash(f"Training & evaluasi 2 model selesai (random_state={rs}). Model aktif: {best_name}.", "success")
        return redirect(url_for("ml.training"))

    has_wp = HasilWP.query.count() > 0
    return render_template("ml_training.html", state=ML_STATE, has_wp=has_wp)


@ml_bp.route("/ml/mode-pengguna", methods=["GET", "POST"])
@login_required
def mode_pengguna():
    kriteria_list = Kriteria.query.order_by(Kriteria.kode_kriteria.asc()).all()
    hasil_prediksi = None

    if request.method == "POST":
        if not ML_STATE["trained"] or ML_STATE["active_model"] is None:
            flash("Latih model ML terlebih dahulu di menu Training & Retrain ML.", "warning")
            return redirect(url_for("ml.training"))

        nama_kandidat = request.form.get("nama_kandidat", "Supplier Baru").strip() or "Supplier Baru"
        input_dict = {"nama_supplier": nama_kandidat}
        vec = []
        for k in kriteria_list:
            v = int(request.form.get(f"nilai_{k.id_kriteria}", 3) or 3)
            v = max(1, min(5, v))
            input_dict[k.kode_kriteria] = v
            vec.append(float(v))

        pred = str(ML_STATE["active_model"].predict(np.array([vec]))[0])
        riwayat = RiwayatPrediksi(
            id_user=current_user.id_user,
            input_json=json.dumps(input_dict, ensure_ascii=False),
            label_prediksi=pred,
            model_digunakan=ML_STATE["active_model_name"],
            tanggal_prediksi=datetime.utcnow(),
        )
        db.session.add(riwayat)
        db.session.commit()
        hasil_prediksi = {"nama": nama_kandidat, "label": pred, "model": ML_STATE["active_model_name"], "inputs": input_dict}
        flash(f"Prediksi untuk {nama_kandidat}: {pred}", "success")

    riwayat_list = RiwayatPrediksi.query.order_by(RiwayatPrediksi.tanggal_prediksi.desc()).limit(20).all()
    return render_template("mode_pengguna.html", kriteria_list=kriteria_list, state=ML_STATE, hasil_prediksi=hasil_prediksi, riwayat_list=riwayat_list)
