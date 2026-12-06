from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id_user = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin, penilai, pimpinan

    def get_id(self):
        return str(self.id_user)


class Kriteria(db.Model):
    __tablename__ = "kriteria"
    id_kriteria = db.Column(db.Integer, primary_key=True)
    kode_kriteria = db.Column(db.String(10), unique=True, nullable=False)
    nama_kriteria = db.Column(db.String(100), nullable=False)
    jenis = db.Column(db.String(10), nullable=False)  # benefit / cost
    bobot = db.Column(db.Float, nullable=False)
    justifikasi = db.Column(db.Text, nullable=True)

    skala_list = db.relationship("SkalaPenilaian", backref="kriteria", cascade="all, delete-orphan")


class SkalaPenilaian(db.Model):
    __tablename__ = "skala_penilaian"
    id_skala = db.Column(db.Integer, primary_key=True)
    id_kriteria = db.Column(db.Integer, db.ForeignKey("kriteria.id_kriteria"), nullable=False)
    nilai_angka = db.Column(db.Integer, nullable=False)  # 1 sampai 5
    keterangan = db.Column(db.String(150), nullable=False)


class Alternatif(db.Model):
    __tablename__ = "alternatif"
    id_alternatif = db.Column(db.Integer, primary_key=True)
    kode_alternatif = db.Column(db.String(20), unique=True, nullable=False)
    nama_supplier = db.Column(db.String(120), nullable=False)
    kategori_bahan = db.Column(db.String(100), nullable=True)
    sumber_umkm = db.Column(db.String(100), nullable=True)
    keputusan_manual = db.Column(db.String(50), nullable=True)  # diisi utk min. 10 data narasumber


class Penilaian(db.Model):
    __tablename__ = "penilaian"
    id_penilaian = db.Column(db.Integer, primary_key=True)
    id_alternatif = db.Column(db.Integer, db.ForeignKey("alternatif.id_alternatif"), nullable=False)
    id_kriteria = db.Column(db.Integer, db.ForeignKey("kriteria.id_kriteria"), nullable=False)
    id_skala = db.Column(db.Integer, db.ForeignKey("skala_penilaian.id_skala"), nullable=False)

    alternatif = db.relationship("Alternatif", backref="penilaian_list")
    kriteria = db.relationship("Kriteria")
    skala = db.relationship("SkalaPenilaian")


class HasilWP(db.Model):
    __tablename__ = "hasil_wp"
    id_hasil = db.Column(db.Integer, primary_key=True)
    id_alternatif = db.Column(db.Integer, db.ForeignKey("alternatif.id_alternatif"), unique=True, nullable=False)
    vektor_s = db.Column(db.Float, nullable=False)
    vektor_v = db.Column(db.Float, nullable=False)
    peringkat = db.Column(db.Integer, nullable=False)
    label_wp = db.Column(db.String(50), nullable=False)
    tanggal_hitung = db.Column(db.DateTime, default=datetime.utcnow)

    alternatif = db.relationship("Alternatif", backref=db.backref("hasil_wp", uselist=False))


class RiwayatPrediksi(db.Model):
    __tablename__ = "riwayat_prediksi"
    id_prediksi = db.Column(db.Integer, primary_key=True)
    id_user = db.Column(db.Integer, db.ForeignKey("users.id_user"), nullable=True)
    input_json = db.Column(db.Text, nullable=False)
    label_prediksi = db.Column(db.String(50), nullable=False)
    model_digunakan = db.Column(db.String(50), nullable=False)
    tanggal_prediksi = db.Column(db.DateTime, default=datetime.utcnow)