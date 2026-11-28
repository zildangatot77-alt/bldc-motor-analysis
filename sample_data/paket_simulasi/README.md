# Paket simulasi BLDC

**DEMO DATA — NOT MEASURED.** Seluruh CSV memuat `is_simulated=True`.
Angka berasal dari simulator empiris orde satu, bukan pengukuran motor nyata
atau bukti spesifikasi perangkat keras. Tanggal UTC Januari 2030 juga sintetis.

Mulai dari **01_simulasi_lengkap.csv** atau tombol **Coba Demo Lengkap**.
Pilih SIM-01 untuk kalibrasi, lalu uji model tersebut pada SIM-02. Sesi ini
independen; jangan gabungkan titik terakhir SIM-01 dan titik pertama SIM-02
sebagai satu interval energi. Setiap sesi berisi 700 sampel, interval 0,1 s,
10 level tahan masing-masing 7 s. Model dilatih pada sampel steady state.

| Berkas | Kegunaan |
| --- | --- |
| 01_simulasi_lengkap.csv | Demo utama: throttle, RPM, V, I, P, dan energi; motor 1, dua sesi. |
| 02_perbandingan_dua_motor.csv | Motor 1 dan 2, dua sesi, 2.800 sampel. Parameter motor sama, derau independen. |
| 03_uji_kualitas_data.csv | Data mentah sengaja rusak untuk memunculkan peringatan; gunakan sesudah demo utama. |
| 04_daya_saja.csv | Integrasi daya watt; RPM/throttle/V/I tidak disediakan. Regresi tidak tersedia. |
| 05_sumber_throttle_rpm.csv | Sumber A: throttle/RPM untuk latihan sinkronisasi dua CSV. |
| 06_sumber_tegangan_arus.csv | Sumber B: V/I, ID dan clock sama dengan A, jitter maksimal 0,03 s. |
| 07_kalibrasi_SIM-01.csv | Latihan impor dan kalibrasi satu sesi. |
| 08_validasi_SIM-02.csv | Validasi model dari SIM-01 tanpa melatih ulang pada SIM-02. |
| manifest.json | Seed, profil, satuan, jumlah baris, checksum, dan kerusakan yang disengaja. |

Untuk dua sumber, impor berkas 05 dan 06 dengan ID sesi/motor yang sudah
tersedia lalu gunakan toleransi sinkronisasi 0,1 s. Jangan menggeser awal
waktu setiap sumber. Kosongnya sensor pada tiap sumber memang disengaja;
pasangan sensor tersedia setelah sinkronisasi. Tidak ada interpolasi RPM.

Energi pada berkas lengkap adalah kumulatif per sesi/motor dari simulator.
Dashboard menghitung ulang energi dengan trapezoida pada interval valid.
Pada skenario kualitas, gap >2 s dan sensor invalid dikecualikan sehingga
hasilnya subtotal interval valid. Gunakan berkas lengkap untuk presentasi
alur normal dan skenario kualitas khusus untuk menjelaskan pemeriksaan data.

Pembuatan ulang (dari root proyek):

```powershell
.\.venv\Scripts\python.exe scripts/generate_sample_pack.py --seed 42
```

Generator hanya berjalan ketika dipanggil. Seed sama menghasilkan CSV dan
manifest yang sama; tidak membutuhkan koneksi jaringan atau perangkat motor.
Panduan penggunaan dashboard tersedia di `PETUNJUK_MENCOBA.md` jika disertakan.
