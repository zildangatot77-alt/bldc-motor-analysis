# Mencoba seluruh dashboard dengan data simulasi

Semua data dalam paket ini **DEMO / SIMULASI — BUKAN PENGUKURAN MOTOR NYATA**. Anda tidak memerlukan flight controller, port COM, atau motor untuk mencoba analisis.

## Cara tercepat

1. Buka `C:\xampp\htdocs\dashboardmetnum`, lalu jalankan **JALANKAN_DASHBOARD.bat**.
2. Pada **Ringkasan**, klik **Coba Demo Lengkap**.
3. Biarkan sesi `SIM-01` dan `SIM-02` dipilih. Gunakan Motor `1`.
4. Paket lengkap menyiapkan model demo dari sampel steady-state `SIM-01`; `SIM-02` tetap terpisah sebagai validasi. Data, metrik, dan grafik dapat langsung diperiksa.
5. Ikuti alur di bawah untuk mencoba ketujuh menu.

Memuat skenario mengganti dataset serta model aktif. Simpan unduhan hasil yang masih Anda perlukan sebelum memuat skenario lain.

## Alur mencoba tujuh menu

| Menu | Yang dicoba |
|---|---|
| **Ringkasan** | Lihat RPM, daya, energi teramati, jumlah sampel, dan RMSE validasi. |
| **Data Uji** | Buka **Data Aktif** untuk melihat kolom, sesi, satuan, dan sampel steady-state/transien. |
| **Perhitungan** | Pada **Regresi RPM**, periksa persamaan dan pembanding NumPy. Pada **Energi Listrik**, lihat daya, energi joule/Wh, dan kontribusi setiap interval. |
| **Grafik** | Coba hover, zoom, pilihan kurva, dan unduh PNG melalui ikon kamera. |
| **Evaluasi** | Periksa RMSE, MAE, R², residual, serta hasil manual dibanding NumPy. |
| **Interpretasi** | Baca temuan yang dihitung dari dataset aktif. |
| **Laporan** | Isi identitas sebagai eksperimen simulasi, klik **Buat Laporan PDF**, lalu **Unduh Laporan PDF**. Coba unduhan CSV juga. |

Untuk menghitung ulang, gunakan **Motor untuk model → 1** dan **Sesi kalibrasi (steady-state) → SIM-01** saja, lalu klik **Hitung & Simpan Model**. Jangan memakai `SIM-02` sekaligus sebagai kalibrasi bila ingin memperlihatkan validasi sesi terpisah. Buka **Lihat rumus, perhitungan, dan pembanding NumPy** untuk rinciannya. Model dapat disimpan melalui **Unduh model & metadata (JSON)**.

Pada sidebar **Filter Pengujian → Pengaturan tambahan**, pilihan **Kondisi respons → Steady-state** membatasi evaluasi pada kondisi stabil. Kembalikan ke **Semua sampel** dan rentang waktu penuh untuk menghitung energi seluruh rekaman. Filter juga membatasi interval energi yang disertakan.

## Pilih skenario lain

Pada **Data Uji**, pilih skenario simulasi yang tersedia lalu klik **Muat Skenario**.

| Skenario | Tujuan |
|---|---|
| Demo lengkap | Pilihan awal untuk mencoba seluruh alur regresi, energi, evaluasi, dan PDF. |
| Perbandingan dua motor | Membandingkan dua motor simulasi. Pilih satu motor pada filter sebelum kalibrasi; satu model berlaku untuk satu motor. |
| Uji kualitas data | Menguji peringatan duplikat, data invalid, timestamp tidak berurutan, dan gap. Peringatan pada skenario ini memang disengaja. |
| Daya saja | Menguji integrasi dari waktu dan daya terukur sintetis. RPM dan regresi tidak dapat dinilai karena tidak disediakan. |

Pada skenario kualitas data, periksa `valid_flag`, pesan pemeriksaan, dan interval yang dikecualikan. Energi yang ditampilkan merupakan subtotal interval valid, bukan perkiraan untuk bagian yang hilang.

## Mencoba impor CSV secara manual

File berada di:

```text
C:\xampp\htdocs\dashboardmetnum\sample_data\paket_simulasi
```

1. Buka **Data Uji → Impor CSV**.
2. Unggah **01_simulasi_lengkap.csv**; periksa mapping otomatis. File ini sudah memuat `SIM-01` dan `SIM-02` untuk satu motor.
3. Gunakan satuan waktu detik, tegangan V, arus A, dan RPM mekanik sesuai kolom file.
4. Klik **Proses & gunakan dataset**, lalu buka **Data Aktif**.
5. Setelah impor manual, hitung model pada **Perhitungan** dengan sesi kalibrasi yang sesuai.

Sebagai alternatif, unggah **07_kalibrasi_SIM-01.csv** dan **08_validasi_SIM-02.csv** bersamaan. **Hapus centang “Sinkronkan file sebagai sumber sensor pada sesi yang sama”**. Keduanya adalah sesi pengulangan independen yang cukup digabung, bukan sensor dari satu pengukuran.

Untuk contoh sensor terpisah, unggah **05_sumber_throttle_rpm.csv** dan **06_sumber_tegangan_arus.csv** bersamaan. Keduanya memakai sesi/motor dan clock yang sama, dengan pergeseran timestamp kecil. Aktifkan sinkronisasi dan gunakan toleransi `0,1 s`. Jangan menggeser awal setiap file menjadi nol secara terpisah. Nomor motor dan Session ID harus tetap sesuai.

File skenario lainnya ialah **02_perbandingan_dua_motor.csv**, **03_uji_kualitas_data.csv**, dan **04_daya_saja.csv**. Untuk daya saja, mapping yang diperlukan adalah waktu dan daya dalam W; kolom RPM/throttle memang tidak tersedia.

Klik **Unduh Paket Simulasi (ZIP)** pada dashboard untuk memperoleh semua CSV. Ekstrak dahulu sebelum memilih CSV pada file uploader. Catatan nama file, satuan, dan jumlah baris tersedia di `README.md` serta `manifest.json` pada folder paket.

Untuk demo singkat, klik **Coba Demo Lengkap**, tunjukkan grafik RPM dan daya, jelaskan bahwa `SIM-01` melatih model dan `SIM-02` menguji model, lalu ekspor PDF/CSV dari **Laporan**. Tunjukkan label simulasi pada hasil unduhan agar audiens memahami asal datanya.

Angka simulasi hanya mendemonstrasikan metode. Kesesuaian terhadap NumPy memverifikasi implementasi; itu bukan kalibrasi sensor. Energi listrik input ESC tidak langsung menunjukkan efisiensi mekanik motor.
