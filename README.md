# SPK Pemilihan Supplier Bahan Baku UMKM (Weighted Product + Machine Learning)

Proyek UAS Berbasis Project Mata Kuliah **Sistem Informasi**.  
Aplikasi web Sistem Pendukung Keputusan (SPK) menggunakan metode **Weighted Product (WP)** untuk menentukan peringkat dan kelayakan supplier bahan baku UMKM di sekitar kampus. Hasil pelabelan dari SPK WP kemudian digunakan sebagai dataset latih bagi model klasifikasi **Machine Learning**, sehingga pengguna akhir pada **Mode Pengguna** cukup menginput nilai kriteria tanpa perlu mengisi bobot.

## Anggota Kelompok & Pembagian Modul

| No | Nama Lengkap | NIM | Akun GitHub | Modul / Tanggung Jawab Utama |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Fahmi Zaki Darmawan | 240605110239 | @fahmizaki45 | Web Core, Database (3NF), Login & RBAC (`admin`, `penilai`, `pimpinan`), Ekspor Laporan |
| 2 | Ahmad Ainur Rafi | 240605110020 | @ainurrafi30 | CRUD Kriteria/Bobot/Skala Dinamis, Mesin Hitung WP (Vektor S, V, Peringkat), Konsolidasi Data UMKM |
| 3 | Ahmad Zamroni | 240605110216 | @Z4m04 | Pelatihan & Evaluasi 2 Model ML (70:30 & 80:20), Fitur Retrain, Mode Pengguna (Prediksi Tanpa Bobot) |
| 4 | Devandriya Athallah Putrayana | 240605110107 | @DevandriyaAP | Pengujian Mode Pengguna (Prediksi Tanpa Bobot), Ekspor Laporan Excel & PDF, Rekap Parameter Individual NIM |

## Fitur Utama

- **Autentikasi & Hak Akses (RBAC)**: 3 peran pengguna (`admin`, `penilai`, `pimpinan`).
- **Manajemen SPK WP Dinamis**: CRUD kriteria, bobot, tabel skala penilaian (terpisah dari tabel penilaian, 3NF), dan data alternatif supplier (≥60 data nyata).
- **Perhitungan Weighted Product**: Perhitungan otomatis vektor $S$, vektor $V$, peringkat, serta ekspor laporan.
- **Pelatihan & Evaluasi Model ML**: Perbandingan 2 model klasifikasi (*Backpropagation/MLP* dan *Decision Tree*) pada skema split 70:30 dan 80:20 dengan *confusion matrix*, akurasi, *precision*, *recall*, F1 per kelas, serta validasi terhadap minimal 10 keputusan manual narasumber.
- **Mode Pengguna**: Form prediksi cepat di mana pengguna cukup menginput nilai kriteria tanpa mengisi bobot untuk mendapatkan label rekomendasi dari model terbaik.

## Rencana Tech Stack

- **Bahasa Pemrograman**: Python 3
- **Framework Web**: Flask *(atau sesuaikan dengan pilihan tim)*
- **Machine Learning**: `scikit-learn`, `pandas`, `numpy`
- **Database**: MySQL / SQLite (skema 3NF, minimal 6 entitas)
- **Antarmuka**: HTML, CSS, Bootstrap / Tailwind CSS

## Struktur Folder

```text
├── app/
│   ├── routes/        # Routing & logika fitur (auth, wp, ml, laporan)
│   ├── models/        # Model database & file model ML tersimpan
│   └── templates/     # Tampilan halaman web (HTML)
├── data/              # Dataset alternatif supplier UMKM (>=60 data)
├── docs/              # Diagram (Konteks, DFD, ERD, Use Case) & dokumentasi
├── requirements.txt   # Daftar library Python yang dibutuhkan
└── README.md
