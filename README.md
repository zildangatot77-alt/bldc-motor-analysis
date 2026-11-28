# PrototypePerformance | BLDC Analytics Lab

Dashboard analisis motor BLDC berbahasa Indonesia dengan dua mode tampilan, navigasi sederhana, dan data demo yang dapat dicoba tanpa hardware.

**Judul akademik:** Sistem Evaluasi Karakteristik dan Kinerja Motor BLDC Drone Berbasis ESC Menggunakan Metode Numerik.

**Folder proyek mandiri:** `C:\xampp\htdocs\dashboardmetnum`.

Baca README dan panduan pada folder utama ini. Berkas di `.backups` merupakan arsip versi sebelumnya dan dapat memuat menu atau tampilan lama; arsip tersebut tidak perlu dihapus untuk memakai versi terbaru.

## Mulai menggunakan

Klik dua kali **JALANKAN_DASHBOARD.bat**. Dashboard langsung membuka **Ringkasan** dengan **Data Demo**. Biarkan jendela terminal terbuka selama aplikasi dipakai; tekan **Ctrl+C** untuk menghentikannya.

Atau jalankan melalui PowerShell:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
$env:BLDC_MODE = 'cloud'
$env:BLDC_ENABLE_HARDWARE = '0'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Buka URL yang dicetak terminal, biasanya `http://127.0.0.1:8501`. Mode `cloud` tetap bisa digunakan di laptop: mode ini menyediakan demo dan analisis tanpa mengaktifkan motor fisik. Apache/XAMPP dan MySQL tidak perlu dinyalakan.

Jika `.venv` sudah tersedia, jangan buat ulang. Untuk komputer baru dengan Python 3.13:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Versi ini memerlukan **Streamlit 1.67 atau lebih baru** sesuai `requirements.txt`, karena memakai tema native terang/gelap dan komponen v2. Environment yang sudah memakai 1.67 dapat langsung digunakan. Jika environment lebih lama, perbarui dengan perintah instalasi requirements di atas.

## Pilih tampilan dan cari menu

Gunakan tombol **Terang** atau **Gelap** pada header. Mode terang memakai putih dan biru royal; mode gelap memakai graphite dengan aksen coral. Pergantian berlaku pada dashboard, form, tabel, dan grafik tanpa memuat ulang dataset atau menghapus model aktif. Pilihan mengikuti preferensi tampilan native Streamlit pada browser pengunjung tersebut.

Tombol tema tidak memerlukan restart server atau refresh halaman. Gunakan **Cari menu** pada header untuk memilih salah satu dari tujuh halaman, atau klik tombol berikon pada sidebar. Pencarian tersebut mencari halaman aplikasi, bukan baris dataset.

## Coba dalam lima menit

Untuk langsung mencoba seluruh fitur, klik **Coba Demo Lengkap** di Ringkasan. Paket ini memuat dua sesi simulasi: `SIM-01` dikalibrasi otomatis dan `SIM-02` dipakai sebagai validasi. Grafik, energi, evaluasi, dan laporan langsung dapat dicoba. Pada **Data Uji**, tersedia empat skenario dan tombol **Unduh Paket Simulasi (ZIP)**. Baca [petunjuk lengkap paket simulasi](sample_data/paket_simulasi/PETUNJUK_MENCOBA.md).

Untuk berlatih kalibrasi manual dengan dataset bawaan awal, ikuti langkah berikut:

1. Buka **Ringkasan**, pilih **Data Demo**, lalu klik **Muat ulang demo** untuk kembali ke sesi `DEMO-*`. Kartu bantuan **Mulai Cepat** berada di bagian bawah Ringkasan.
2. Buka **Filter Pengujian** pada sidebar. Pilih kedua sesi `DEMO-01` dan `DEMO-02`, Motor `1`, serta rentang waktu penuh pada **Pengaturan tambahan**.
3. Buka **Perhitungan → Regresi RPM**. Gunakan `DEMO-01` saja untuk kalibrasi, lalu klik **Hitung & Simpan Model**. `DEMO-02` menjadi sesi validasi.
4. Buka tab **Energi Listrik** untuk melihat energi dan kontribusi setiap interval.
5. Periksa **Evaluasi**, **Grafik**, dan **Interpretasi**.
6. Buka **Laporan**, isi identitas, klik **Buat Laporan PDF**, lalu **Unduh Laporan PDF**.

Data demonstrasi selalu diberi label simulasi. Model dan laporan demo bukan hasil pengujian motor nyata.

## Menu dashboard

| Menu | Kegunaan |
| --- | --- |
| Ringkasan | KPI, grafik awal, Mulai Cepat, Simulasi Motor, dan Uji Motor Lokal |
| Data Uji | Unggah CSV, periksa kolom dan satuan, lihat data, simpan riwayat |
| Perhitungan | Model throttle–RPM dan energi listrik dengan metode numerik manual |
| Grafik | Jelajahi kurva, bandingkan sesi, unduh gambar |
| Evaluasi | Periksa RMSE, MAE, R², residual, dan pembanding NumPy |
| Interpretasi | Baca pembahasan yang dihitung dari data |
| Laporan | Unduh PDF dan CSV hasil analisis |

Pilih sumber **Data Demo**, **Unggah CSV**, atau **Telemetri Lokal** melalui kontrol sumber data pada Ringkasan. Filter sesi dan motor berada di **Filter Pengujian**; rentang waktu dan filter lanjutan ada di **Filter Pengujian → Pengaturan tambahan**. **Kondisi respons → Steady-state** membantu evaluasi model saat stabil; gunakan **Semua sampel** untuk menghitung energi seluruh rekaman. Filter waktu atau respons juga membatasi interval energi yang dihitung.

## Panduan

- [Panduan penggunaan lengkap sampai deploy](PANDUAN_PENGGUNAAN_DAN_DEPLOY.md).
- [Skenario demo presentasi 5–7 menit](PANDUAN_DEMO.md), juga dapat diunduh melalui tombol **Unduh Panduan Demo** di Ringkasan.
- [Langkah GitHub dan Streamlit Cloud](DEPLOYMENT.md).
- [Skrip PowerShell pemeriksaan dan unggah GitHub](scripts/DEPLOY_GITHUB_STREAMLIT.ps1); langkah browser hosting dijelaskan pada DEPLOYMENT.md.
- [Rumus dan batas interpretasi](docs/ACADEMIC_METHODS.md).
- [Konfigurasi ArduPilot dan test bench lokal](docs/ARDUPILOT.md).
- [Catatan lingkungan serta batas verifikasi](docs/VERIFICATION.md).

## Metode dan data

Regresi Least Squares dan integrasi Trapezoidal dihitung manual. NumPy dipakai untuk memverifikasi implementasi. Data kalibrasi dipisahkan dari validasi berdasarkan sesi, bukan pembagian sampel acak.

CSV dinormalisasi ke `time_s`, `throttle_command_pct`, `rpm`, `voltage_v`, `current_a`, `power_w`, identitas sesi/motor, dan penanda simulasi/kualitas data. Pilihan satuan mencakup detik/milidetik/mikrodetik, V/mV, A/mA, RPM/rad/s/eRPM. CSV daya terukur langsung juga dapat diintegrasikan jika waktu tersedia.

CSV ArduPilot yang didukung adalah tabel terstruktur ESC/RCOU/BAT. File `.bin` mentah perlu diekspor terlebih dahulu. PWM RCOU memerlukan pemilihan kanal dan endpoint yang benar sebelum dinormalisasi. Arus BAT adalah arus seluruh sistem; tidak disamakan dengan arus ESC individual. Contoh CSV berada pada `sample_data/`.

Batas gap integrasi berlaku konsisten pada seluruh menu dan laporan. Nilai kosong atau gap yang ditolak tidak diisi dengan data simulasi. Energi input ESC tidak langsung menunjukkan efisiensi mekanik motor; dibutuhkan pengukuran mekanik seperti torsi.

## Tampilan belum berubah?

Setelah pemasangan pembaruan source atau konfigurasi, hentikan server lama dengan **Ctrl+C**, jalankan kembali launcher dari folder mandiri, lalu lakukan hard refresh browser dengan **Ctrl+F5**. Mengubah konfigurasi tema Streamlit dapat memerlukan restart server.

Langkah ini berbeda dari penggunaan tombol **Terang/Gelap** sehari-hari: tombol tema tidak memerlukan restart dan mempertahankan dataset serta model pada sesi aktif. Hard refresh atau restart dapat memulai sesi baru; unduh CSV, PDF, dan JSON model terlebih dahulu jika ingin menyimpan pekerjaan.

## Pengujian dan batas penggunaan

```powershell
cd C:\xampp\htdocs\dashboardmetnum
.\.venv\Scripts\python.exe -m pytest -q
```

Hardware fisik hanya tersedia melalui backend lokal dengan konfigurasi eksplisit, pemetaan ESC, kualifikasi SITL, dan konfirmasi operator. Tidak ada kendali motor publik. Mulailah dari demo dan pemantauan lokal tanpa actuation; ikuti panduan ArduPilot sebelum mengaktifkan hardware.

Riwayat cloud bersifat sementara. Unduh CSV, PDF, dan JSON model untuk menyimpan hasil. Penyimpanan multiuser permanen dan sinkronisasi telemetri cloud belum disediakan. Source yang siap deploy bukan bukti bahwa publikasi, SITL, atau pengujian motor nyata sudah dilakukan.
