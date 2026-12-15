# Panduan Menjalankan Aplikasi SPK Supplier UMKM

## Persiapan
1. Pastikan Python 3 terpasang.
2. Clone repositori ini.
3. Pasang dependensi: `pip install -r requirements.txt`

## Menjalankan
1. Jalankan aplikasi: `python run.py`
2. Buka alamat lokal yang ditampilkan di terminal pada browser.
3. Login sesuai peran: admin, pimpinan UMKM, atau pengguna.

## Fitur Utama
- CRUD kriteria, bobot, dan skala penilaian 1-5
- Perhitungan Weighted Product: vektor S, vektor V, dan peringkat supplier
- Mode pengguna: prediksi supplier tanpa mengatur bobot
- Perbandingan model MLP dan Decision Tree pada split 70:30 dan 80:20
- Ekspor laporan Excel dan PDF
