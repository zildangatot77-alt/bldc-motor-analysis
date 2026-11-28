# Panduan penggunaan sampai deploy

**PrototypePerformance | BLDC Analytics Lab**

Proyek mandiri berada di:

```text
C:\xampp\htdocs\dashboardmetnum
```

Folder ini terpisah dari `praktikum8_zildan`. Aplikasi berjalan melalui Python dan Streamlit; Apache, MySQL, dan XAMPP tidak perlu dinyalakan. Lokasi di `htdocs` hanya merupakan lokasi penyimpanan proyek.

Alur yang disarankan: **jalankan dashboard → coba demo → analisis → ekspor → GitHub → Streamlit Cloud**.

Dashboard menyediakan mode terang dan gelap serta tujuh menu berbahasa Indonesia. Untuk latihan presentasi singkat, gunakan [PANDUAN_DEMO.md](PANDUAN_DEMO.md). Tombol **Unduh Panduan Demo** pada Ringkasan menyediakan unduhan panduan tersebut; bantuan **Mulai Cepat** berada di bagian bawah Ringkasan.

Gunakan panduan pada root proyek ini. Folder `.backups` berisi arsip versi lama dan tidak perlu diubah atau dihapus untuk memakai dashboard terbaru.

## 1. Buka proyek yang benar di VS Code

1. Buka VS Code.
2. Pilih **File → Open Folder**.
3. Pilih `C:\xampp\htdocs\dashboardmetnum`.
4. Pastikan Explorer menampilkan `app.py`, `requirements.txt`, `components`, dan `views` langsung di folder utama.
5. Pilih **Terminal → New Terminal**, gunakan PowerShell.

Selanjutnya, jalankan semua perintah dari folder mandiri tersebut. Hindari menggunakan terminal yang masih berada di folder praktikum lama.

## 2. Jalankan dashboard lokal

Untuk penggunaan harian, klik dua kali **JALANKAN_DASHBOARD.bat** di folder proyek. Launcher menjalankan mode analisis/demo dan membuka browser. Biarkan jendela terminal terbuka selama menggunakan aplikasi. Anda juga dapat membuka `dashboardmetnum.code-workspace` untuk masuk ke proyek mandiri di VS Code.

Jika `.venv` proyek mandiri sudah disiapkan, tidak perlu membuat virtual environment ulang. Jalankan:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
$env:BLDC_MODE = 'cloud'
$env:BLDC_ENABLE_HARDWARE = '0'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Buka URL yang dicetak terminal, biasanya:

```text
http://127.0.0.1:8501
```

Aplikasi langsung membuka **Ringkasan** dengan sidebar seperti dashboard pada umumnya. Halaman pengenalan tetap dapat dibuka dari sidebar atau dengan menambahkan `?view=welcome` pada URL.

Biarkan terminal terbuka selama aplikasi dipakai. Tekan **Ctrl+C** untuk menghentikan server. Mode bernama `cloud` tetap boleh dipakai di laptop: mode ini menyediakan analisis dan simulasi tanpa mengaktifkan kendali motor fisik.

### Jika dipasang di komputer baru

Pasang Python 3.13, lalu jalankan langkah berikut satu kali:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Setelah selesai, gunakan perintah menjalankan dashboard di atas. Tidak diperlukan aktivasi `.venv`, sehingga tidak perlu mengubah execution policy PowerShell.

Versi ini memerlukan **Streamlit minimal 1.67** untuk tema native terang/gelap dan komponen v2. Environment yang sudah memakai 1.67 dapat langsung digunakan; environment lama perlu diperbarui dengan `pip install -r requirements.txt` melalui interpreter `.venv` yang sama.

### Jika tampilan lama masih muncul

1. Hentikan server lama dengan **Ctrl+C**.
2. Jalankan kembali dari folder `C:\xampp\htdocs\dashboardmetnum`.
3. Pada browser tekan **Ctrl+F5** untuk memuat ulang tanpa cache.
4. Pastikan alamat yang dibuka sesuai port yang dicetak terminal.

Perubahan source atau konfigurasi tema Streamlit dapat memerlukan restart server. Jangan menjalankan server lama dari folder praktikum bersamaan pada port yang sama. Hard refresh atau restart dapat memulai sesi baru; unduh CSV, PDF, dan JSON model lebih dahulu jika ingin menyimpan pekerjaan.

### Pilih Terang atau Gelap tanpa mengulang analisis

Klik **Terang** atau **Gelap** pada header. Mode terang menggunakan putih dan biru royal; mode gelap menggunakan graphite dan aksen coral. Pergantian berlaku untuk keseluruhan antarmuka, termasuk form, tabel, dan grafik.

Tombol ini mengganti preferensi tampilan native Streamlit untuk browser pengunjung tersebut. Memakainya tidak memerlukan restart server, hard refresh, atau pemuatan dataset ulang. Dataset dan model yang sudah dikalibrasi tetap tersedia pada sesi aktif. Browser menyimpan preferensi tampilan; ini berbeda dari penyimpanan dataset/model, yang tetap mengikuti masa hidup sesi.

Gunakan **Cari menu** pada header untuk memilih halaman dengan mengetik nama menu, lalu pilih hasilnya. Sidebar juga menyediakan tujuh tombol menu berikon. **Cari menu** memindahkan halaman aplikasi; kontrol tersebut tidak mencari nilai pada tabel pengukuran.

## 3. Kenali tujuh menu dashboard

| Menu | Fungsi utama |
| --- | --- |
| Ringkasan | Ringkasan sesi, KPI, grafik, simulator, dan test bench lokal |
| Data Uji | Impor CSV, mapping kolom, pemeriksaan, dan riwayat |
| Perhitungan | Regresi Least Squares dan integrasi Trapezoidal manual |
| Grafik | Delapan jenis grafik interaktif |
| Evaluasi | RMSE, MAE, R², residual, dan verifikasi integrasi |
| Interpretasi | Pembahasan teknik berbasis hasil perhitungan |
| Laporan | Identitas eksperimen, PDF, dan ekspor CSV |

Sumber data mempunyai tiga pilihan:

- **Data Demo:** dataset contoh dan simulator, tanpa hardware.
- **Unggah CSV:** hasil pengukuran yang diimpor melalui Data Uji.
- **Telemetri Lokal:** sambungan ArduPilot pada komputer operator, dengan konfigurasi terpisah.

Pada Ringkasan tersedia tab **Ringkasan**, **Simulasi Motor**, dan **Uji Motor Lokal**. Banner halaman menunjukkan sumber dan cakupan data; kartu KPI berisi hasil yang dihitung dari data aktif, dan grafik berada pada panel tersendiri. Halaman pengenalan proyek tetap tersedia sebagai halaman opsional; alur sehari-hari langsung dimulai dari dashboard.

Buka **Filter Pengujian** pada sidebar untuk memilih sesi dan motor. Bagian **Pengaturan tambahan** di dalamnya menyediakan rentang waktu, jenis uji, pengulangan tertentu, dan kondisi respons. Pilihan pengulangan yang kosong berarti semua pengulangan dipakai. Filter dilipat secara awal agar navigasi tetap ringkas; membuka atau menutupnya tidak mengubah hasil. Jika tabel atau grafik kosong, periksa pilihannya terlebih dahulu.

Label **DEMO / SIMULASI** berarti angka tersebut bukan hasil pengukuran hardware.

## 4. Latihan pertama dengan dataset demo

### Coba seluruh fitur tanpa unggah CSV

**Pilihan paling cepat:** klik **Coba Demo Lengkap** pada Ringkasan. Tombol ini mengganti data aktif dengan dua sesi simulasi dan menyiapkan model dari `SIM-01` saja; `SIM-02` tetap menjadi validasi. Buka setiap menu hingga **Laporan** tanpa perlu unggah atau kalibrasi manual. Untuk mengulang perhitungan, gunakan sesi `SIM-01` pada halaman Perhitungan.

Paket CSV berada di `sample_data/paket_simulasi/`. Pada **Data Uji → Impor CSV**, buka **Paket data simulasi siap pakai** untuk memilih skenario lengkap, dua motor, kualitas data, atau daya saja. Klik **Muat Skenario** untuk memakainya, atau **Unduh Paket Simulasi (ZIP)** untuk berlatih impor sendiri. Petunjuk lengkap ada pada [PETUNJUK_MENCOBA.md](sample_data/paket_simulasi/PETUNJUK_MENCOBA.md). Memuat skenario mengganti dataset/model aktif; unduh hasil sebelumnya jika diperlukan.

### Latihan kalibrasi manual dengan dataset bawaan awal

Pada **Ringkasan**, gunakan sumber data **Data Demo**, lalu klik **Muat ulang demo** untuk memakai dataset awal `DEMO-01` dan `DEMO-02`. Langkah ini juga diperlukan setelah mencoba paket `SIM-01`/`SIM-02`: memilih sumber Data Demo saja tidak memulihkan dataset awal. Tombol ini mengganti dataset serta menghapus model kalibrasi aktif; simpan unduhan yang masih diperlukan terlebih dahulu.

Untuk latihan awal, gunakan pengaturan sidebar berikut:

| Pengaturan | Pilihan |
| --- | --- |
| Sesi eksperimen | `DEMO-01` dan `DEMO-02` |
| Motor | `1` |
| Rentang waktu | Seluruh rentang |
| Kondisi respons | Semua sampel |

Lihat KPI dan grafik pada tab **Ringkasan**. Pada latihan manual ini, RMSE belum muncul sebelum model dikalibrasi dan tersedia data validasi terpisah. Jika menggunakan **Coba Demo Lengkap**, model `SIM-01` sudah disiapkan otomatis dan sesi validasinya adalah `SIM-02`.

## 5. Hitung model regresi throttle–RPM

Langkah berikut memakai dataset bawaan `DEMO-01`/`DEMO-02`. Jika Anda tetap memakai paket lengkap, pilih `SIM-01` saja sebagai kalibrasi dan sisakan `SIM-02` untuk validasi.

1. Buka **Perhitungan → Regresi RPM**.
2. Pilih **Motor untuk model → 1**.
3. Pada **Sesi kalibrasi (steady-state)**, pilih **DEMO-01 saja**.
4. Klik **Hitung & Simpan Model**.
5. Periksa koefisien `a`, `b`, persamaan, jumlah sampel, grafik, dan pembanding NumPy.
6. Ubah **Throttle untuk prediksi (%)** untuk mencoba prediksi RPM.

`DEMO-02` otomatis menjadi data validasi karena tidak dipilih sebagai sesi kalibrasi. Tidak ada langkah memilih sesi validasi secara terpisah. Biarkan kedua sesi tetap tersedia pada sidebar agar hasil validasi bisa dihitung.

Jika semua sesi dipakai untuk kalibrasi, tidak ada sesi independen yang tersisa untuk validasi. Pembagian ini berdasarkan sesi eksperimen, bukan sampel acak yang berdekatan.

Kalibrasi memakai sampel yang teridentifikasi steady-state. Klasifikasi tersebut adalah heuristik: periksa grafik sebelum menganggap semua kandidat benar-benar stabil. Prediksi di luar rentang kalibrasi diberi peringatan ekstrapolasi.

### Simpan dan buka kembali model

Klik **Unduh model & metadata (JSON)**. Untuk membuka model tersebut di sesi berikutnya, buka **Buka model kalibrasi tersimpan (JSON)**, pilih file, lalu klik **Gunakan model dari file**.

Model menyertakan identitas motor, sesi kalibrasi, rentang throttle, jumlah sampel, dan status simulasi. Pilih motor yang sesuai di sidebar. Mengunggah dataset baru menghapus model aktif; kalibrasikan ulang atau impor JSON kembali. Model demo tidak menjadi model terkalibrasi untuk motor nyata hanya karena struktur filenya valid.

## 6. Hitung energi dan evaluasi hasil

Buka **Perhitungan → Energi Listrik**. Hasil dihitung otomatis:

```text
Daya = tegangan × arus
Energi interval = (daya awal + daya akhir) / 2 × selisih waktu
Energi Wh = energi joule / 3600
```

Periksa kontribusi interval, energi kumulatif, pembanding NumPy, dan peringatan data hilang. Default **Gap maksimum yang boleh diintegrasikan (s)** adalah **2 detik**. Nilai yang dipilih berlaku pada seluruh menu, ekspor hasil, dan PDF.

Interval yang melintasi gap terlalu besar atau sensor invalid dikecualikan. Karena itu energi yang dilaporkan merupakan subtotal interval yang benar-benar tercakup, bukan perkiraan tersembunyi untuk bagian data yang hilang.

Pada **Evaluasi**, periksa RMSE, MAE, R² dan residual dari sesi validasi. Untuk mengevaluasi model statis hanya pada kondisi stabil, pilih **Filter Pengujian → Pengaturan tambahan → Kondisi respons → Steady-state**.

| Istilah | Arti praktis |
| --- | --- |
| RMSE | Besar error prediksi; lebih menonjolkan error besar |
| MAE | Rata-rata selisih absolut RPM aktual dan prediksi |
| R² | Ukuran kesesuaian model terhadap variasi data yang dinilai |
| Residual | RPM aktual dikurangi RPM prediksi |

Jangan menyatakan model sudah akurat hanya dari satu angka. Periksa residual, jumlah sampel, rentang throttle, serta kondisi pengukuran.

Kembalikan ke **Semua sampel** dan rentang waktu penuh sebelum menghitung energi seluruh rekaman. Filter steady-state dan filter waktu mengurangi interval yang dianalisis; hasilnya tidak lagi mewakili seluruh sesi.

Kesesuaian dengan NumPy memverifikasi implementasi algoritma. Akurasi sensor memerlukan alat ukur independen. Konsumsi listrik yang lebih rendah tidak otomatis membuktikan efisiensi mekanik motor lebih tinggi.

## 7. Jelajahi grafik dan buat laporan

Pada **Grafik**, gunakan **Grafik yang ditampilkan** untuk memilih kurva. Arahkan kursor untuk membaca nilai, gunakan drag untuk zoom, klik legenda untuk menyembunyikan kurva, dan gunakan ikon kamera untuk mengunduh PNG.

Menu **Interpretasi** menampilkan pembahasan berdasarkan parameter yang dihitung pada dataset aktif.

Untuk laporan:

1. Buka **Laporan**.
2. Isi **Nama eksperimen**, **Nama peneliti / operator**, **Konfigurasi motor**, **Konfigurasi ESC**, serta **Kondisi eksperimen**.
3. Klik **Buat Laporan PDF**.
4. Klik **Unduh Laporan PDF**.
5. Unduh **CSV hasil pengolahan + energi** dan/atau **CSV data sesi lengkap** bila diperlukan.

PDF mengikuti data dan filter aktif. Jika dataset, filter, model, referensi energi, atau batas gap berubah, susun ulang laporan. Label simulasi tetap disertakan. Simpan file unduhan karena state browser/cloud dapat hilang setelah sesi berakhir atau server dimulai ulang.

## 8. Gunakan CSV milik sendiri

1. Buka **Data Uji → Impor CSV**.
2. Unggah satu atau beberapa CSV.
3. Periksa preview dan mapping nama kolom.
4. Periksa Session ID, Motor ID, satuan waktu, satuan sensor, dan asal arus.
5. Klik **Proses & gunakan dataset**.
6. Buka tab **Data Aktif** untuk memeriksa tabel dan pesan kualitas data.
7. Kalibrasikan model dengan data yang baru dimuat.

Untuk latihan lengkap, gunakan `sample_data/paket_simulasi/01_simulasi_lengkap.csv` yang memuat `SIM-01` dan `SIM-02`. Contoh awal `sample_data/demo_bldc.csv` juga tetap tersedia. Format internal utama:

| Kolom | Isi / satuan |
| --- | --- |
| time_s | Detik pada clock eksperimen |
| throttle_command_pct | Persentase perintah |
| rpm | RPM mekanik |
| voltage_v | Volt |
| current_a | Ampere |
| power_w | Watt, dapat dihitung dari V × I |
| session_id, motor_id | Identitas sesi dan motor |
| is_simulated, valid_flag | Status simulasi dan kualitas sampel |

CSV hanya berisi `time_s` dan `power_w` terukur juga dapat diintegrasikan; regresi tetap memerlukan throttle dan RPM. Sensor yang hilang tidak diisi angka simulasi.

Pilihan konversi mencakup s/ms/us, V/mV, A/mA, RPM mekanik, rad/s, dan eRPM. eRPM memerlukan jumlah pasangan kutub motor yang benar. Jangan mengonversi ulang RPM yang sudah dikoreksi firmware.

**Beberapa file:** aktifkan sinkronisasi hanya jika file merupakan sumber sensor dari eksperimen yang sama dengan clock yang sama atau offset yang diketahui. Untuk pengulangan eksperimen independen, gunakan Session ID berbeda dan jangan menyinkronkannya sebagai satu pengukuran.

Jika mengunggah **07_kalibrasi_SIM-01.csv** dan **08_validasi_SIM-02.csv** bersamaan, **hapus centang** pada **Sinkronkan file sebagai sumber sensor pada sesi yang sama**. Checkbox awalnya dicentang untuk beberapa file; kedua file tersebut adalah sesi independen. Untuk pasangan sensor **05_sumber_throttle_rpm.csv** dan **06_sumber_tegangan_arus.csv**, aktifkan sinkronisasi dengan toleransi `0,1 s`: keduanya memakai clock yang sama dengan offset kecil. Jangan menggeser awal setiap file menjadi nol secara terpisah. Lihat [petunjuk paket](sample_data/paket_simulasi/PETUNJUK_MENCOBA.md).

**ArduPilot:** gunakan CSV terstruktur ESC, RCOU, atau BAT; `.bin` dan campuran pesan mentah perlu diekspor terlebih dahulu. PWM RCOU tidak otomatis menjadi persen throttle: kanal dan endpoint harus dikonfigurasi sesuai hardware. Arus BAT mengukur seluruh sistem, sedangkan arus ESC mengikuti sensor ESC terkait. Pastikan pemetaan index ESC dan identitas motor benar.

Tab **Riwayat** membuka kembali dataset yang disimpan. Pada cloud, riwayat hanya untuk sesi pengunjung saat ini dan dapat hilang saat sesi/server berakhir.

## 9. Coba simulator yang bergerak

1. Buka **Ringkasan → Simulasi Motor**.
2. Atur **Virtual throttle (%)** dan **Durasi demo (s)**.
3. Klik **Mulai Simulasi**.
4. Ubah throttle selama berjalan untuk menghasilkan beberapa level pengujian.
5. Tunggu selesai atau klik **Hentikan Simulasi**.
6. Klik **Gunakan sesi demo untuk analisis**, atau unduh CSV simulasi.

Pencatatan berlangsung pada worker terpisah dari refresh tampilan. Satu rekaman dengan satu nilai throttle saja tidak cukup untuk menghitung slope regresi. Untuk validasi independen, gunakan sesi atau pengulangan lain dengan ID berbeda. Memuat rekaman sebagai data aktif mengganti dataset dan menghapus model aktif. Saat presentasi, lakukan bagian ini setelah demo utama agar hasil model dan laporan sebelumnya tidak terhapus.

## 10. Jalankan pemeriksaan sebelum deploy

Hentikan server dengan **Ctrl+C**, lalu jalankan:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
```

Pastikan tidak ada kegagalan sebelum mengunggah perubahan. Tes software mencakup simulasi/fake transport dan bukan bukti keberhasilan motor nyata, firmware, atau SITL sungguhan. Status pemeriksaan yang benar-benar dijalankan dicatat pada [docs/VERIFICATION.md](docs/VERIFICATION.md).

## 11. Siapkan Git dan repository GitHub

Periksa Git:

```powershell
git --version
```

Jika belum dikenali, pasang [Git for Windows](https://git-scm.com/download/win), lalu tutup dan buka kembali VS Code. Siapkan akun GitHub milik Anda.

Di GitHub pilih **New repository**, beri nama misalnya `bldc-analytics-lab`, lalu buat repository kosong. Pilih visibilitas sesuai kebutuhan. Jangan tambahkan README atau `.gitignore` dari halaman GitHub karena proyek sudah memilikinya. Lihat [panduan resmi pembuatan repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository).

Inisialisasi repository lokal di folder mandiri:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
git init
git branch -M main
git config user.name "NAMA_ANDA"
git config user.email "EMAIL_GITHUB_ANDA"
git add .
git status
```

Ganti identitas dengan milik Anda. Pengaturan nama/email ini hanya berlaku untuk repository tersebut. Periksa bahwa `.venv`, `.env`, `.streamlit/secrets.toml`, database, log, dan data pribadi tidak ikut. `.gitignore` sudah mengecualikan berkas runtime umum.

Kemudian:

```powershell
git commit -m "Build BLDC Analytics Lab"
git remote add origin https://github.com/USERNAME/bldc-analytics-lab.git
git push -u origin main
```

Ganti URL dengan repository yang benar-benar dibuat. Jika muncul login, selesaikan autentikasi GitHub pada browser atau credential manager. Jangan menuliskan password/token di source code.

Setelah push, pastikan halaman utama repository memperlihatkan `app.py`, `requirements.txt`, `.streamlit`, `components`, `views`, dan folder sumber lain. **Isi folder `dashboardmetnum` menjadi root repository**, bukan folder praktikum induknya.

## 12. Deploy ke Streamlit Community Cloud

Buka [Streamlit Community Cloud](https://share.streamlit.io/), login, lalu hubungkan GitHub. Pilih **Create app** dan gunakan aplikasi yang sudah ada pada GitHub.

Isi konfigurasi berikut:

| Pengaturan | Nilai |
| --- | --- |
| Repository | `USERNAME/bldc-analytics-lab` |
| Branch | `main` |
| Main file path | `app.py` |
| Advanced settings → Python version | `3.13`, sesuai lingkungan lokal yang disiapkan |
| Secrets | Kosong untuk demo dan analisis CSV |

Simpan pengaturan, klik **Deploy**, dan tunggu build. `requirements.txt` berisi dependensi cloud; jangan mengaktifkan flag hardware lokal pada hosting. Ikuti [panduan deployment resmi Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

`requirements.txt` harus ikut di repository agar paket Python dipasang. Lihat [dokumentasi dependency Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies). Langkah deployment tambahan terdapat pada [DEPLOYMENT.md](DEPLOYMENT.md).

Jika build gagal, buka log dan periksa error sebelum mencoba lagi. Jangan menganggap aplikasi sudah online hanya karena source berhasil di-push.

Setelah berhasil, gunakan URL yang benar-benar ditampilkan Streamlit. URL itu dapat dibuka di laptop atau HP. Alamat `127.0.0.1` hanya mengarah ke perangkat lokal dan bukan tautan publik.

## 13. Periksa aplikasi online dan kirim pembaruan

Periksa langsung dari URL deployment:

- Ringkasan dan sidebar terbuka.
- Tombol **Terang/Gelap** mengganti tampilan tanpa mengulang analisis.
- **Coba Demo Lengkap** memuat `SIM-01`/`SIM-02` dan keduanya berlabel simulasi.
- Skenario serta unduhan ZIP tersedia pada **Data Uji → Impor CSV**.
- Regresi dapat dikalibrasi dan sesi validasi muncul.
- Upload CSV berfungsi.
- Grafik dapat digunakan.
- PDF, CSV, dan model JSON dapat diunduh.
- Tidak tersedia kendali untuk menyalakan motor fisik melalui cloud.

Untuk memperbarui kode, edit file di proyek mandiri, jalankan tes, lalu:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
git add .
git commit -m "Update BLDC dashboard"
git push origin main
```

Community Cloud memproses perubahan pada repository yang terhubung. Periksa log dan aplikasi setelah pembaruan. Lihat [dokumentasi pengelolaan aplikasi](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

## 14. Jika ingin memakai ArduPilot

Mulailah dari simulasi. Detail wiring, pemetaan ESC, firmware, telemetri, dan kualifikasi SITL terdapat pada [docs/ARDUPILOT.md](docs/ARDUPILOT.md). Jangan mengaktifkan hardware hanya untuk menghilangkan pesan gate keselamatan.

Pemantauan lokal read-only dapat disiapkan dengan:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
$env:BLDC_MODE = 'local'
$env:BLDC_ENABLE_HARDWARE = '0'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Buka **Ringkasan → Uji Motor Lokal**, pilih port dan baud rate yang sesuai, lalu **Hubungkan**. Aliran telemetri dan mapping motor harus dikonfigurasi sesuai perangkat sebelum nilai sensor dapat diatribusikan dengan benar. Jangan memakai nilai mapping contoh sebagai konfigurasi universal.

Motor Test nyata hanya dilakukan pada komputer operator setelah pemeriksaan SITL dan hardware, tanpa propeller, pada dudukan kuat, dengan operator di lokasi serta pemutus daya fisik. Software Stop adalah perlindungan tambahan. Dashboard online tidak mengakses COM/USB laptop pengunjung dan tidak boleh dipakai untuk actuation publik.

## 15. Pemecahan masalah singkat

| Gejala | Langkah |
| --- | --- |
| Ingin mengganti warna dashboard | Klik Terang atau Gelap pada header; tidak perlu restart atau memuat ulang dataset. |
| Tampilan/kontrol masih versi lama | Simpan pekerjaan, hentikan server lama, mulai kembali proyek mandiri, lalu Ctrl+F5. |
| Tidak menemukan filter | Buka Filter Pengujian pada sidebar, lalu Pengaturan tambahan jika perlu. |
| Komponen tema tidak tersedia | Pastikan environment memakai Streamlit minimal 1.67; pasang ulang requirements.txt dengan interpreter .venv yang sama. |
| Sesi DEMO-01/DEMO-02 tidak muncul | Pada Ringkasan, pilih Data Demo lalu klik Muat ulang demo. Untuk paket lengkap, gunakan SIM-01/SIM-02. |
| File Python `.venv` tidak ditemukan | Pastikan berada di folder mandiri; gunakan langkah instalasi komputer baru jika `.venv` memang belum tersedia. |
| `No module named streamlit` | Jalankan `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. |
| Port 8501 digunakan | Tambahkan `--server.port 8502`, kemudian buka URL yang dicetak. |
| `app.py` tidak ditemukan | Jalankan `cd C:\xampp\htdocs\dashboardmetnum` terlebih dahulu. |
| Git tidak dikenali | Pasang Git lalu buka ulang VS Code. |
| Commit meminta nama/email | Jalankan `git config user.name` dan `git config user.email` seperti panduan. |
| Tidak ada metrik validasi | Sisakan sesi di luar kalibrasi dan pastikan sesi itu tetap dipilih pada sidebar. |
| Model regresi gagal | Perlu beberapa level throttle dan cukup sampel steady-state valid. |
| Energi mengecil setelah filter | Filter mengurangi interval yang dihitung; gunakan Semua sampel dan rentang penuh untuk seluruh rekaman. |
| PDF diminta disusun ulang | Data, filter, model, referensi, atau pengaturan integrasi berubah; susun PDF lagi. |
| Riwayat cloud hilang | Riwayat bersifat sementara; gunakan CSV/PDF/JSON unduhan untuk menyimpan hasil. |
| Build cloud gagal | Periksa log, path `app.py`, keberadaan `requirements.txt`, dan versi Python. |
| Tidak ada RPM nyata | Periksa dukungan sensor, streaming telemetri, dan pemetaan ESC; aplikasi tidak membuat sensor palsu. |

Panduan ini menjelaskan langkah yang perlu dijalankan dengan akun dan perangkat pengguna. **Tidak menyatakan bahwa GitHub push, deployment publik, SITL sungguhan, atau pengujian motor nyata sudah dilakukan.**
