# Rekap Parameter Individual Berdasarkan NIM

Rekap parameter personalisasi tiap anggota untuk perhitungan Weighted Product (WP) tulis tangan dan pelatihan model Machine Learning.

| Nama Anggota | NIM | Bobot WP (w) | random_state | Split ML |
| :--- | :--- | :--- | :--- | :--- |
| Fahmi Zaki Darmawan | 240605110239 | (1, 3, 4, 10, 5) | 239 | 80:20 |
| Ahmad Ainur Rafi | 240605110020 | (1, 1, 3, 1, 1) | 20 | 70:30 |
| Ahmad Zamroni | 240605110216 | (1, 3, 2, 7, 2) | 216 | 70:30 |
| Devandriya Athallah Putrayana | 240605110107 | (1, 2, 1, 8, 3) | 107 | 80:20 |

## Kriteria

| Kode | Kriteria | Jenis |
| :--- | :--- | :--- |
| C1 | Harga Bahan Baku | Cost |
| C2 | Kualitas & Kesegaran Bahan | Benefit |
| C3 | Ketersediaan Stok | Benefit |
| C4 | Jarak Lokasi | Cost |
| C5 | Pelayanan & Pengiriman | Benefit |

Bobot mentah (w) dinormalisasi menjadi W dengan membagi tiap bobot terhadap total bobot. Pada metode WP, kriteria Benefit berpangkat positif dan kriteria Cost berpangkat negatif saat menghitung vektor S, lalu vektor V diperoleh dari vektor S dibagi total seluruh vektor S.
