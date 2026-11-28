# Panduan demo presentasi 5–7 menit

**PrototypePerformance | BLDC Analytics Lab**

Tujuan demo: memperlihatkan alur data → model RPM → energi → evaluasi → laporan menggunakan simulasi yang diberi label jelas. Tidak memerlukan flight controller atau motor nyata.

**Jalur langsung:** klik **Coba Demo Lengkap** di Ringkasan untuk menyiapkan model `SIM-01` dan validasi `SIM-02` otomatis. Ikuti [petunjuk paket simulasi](sample_data/paket_simulasi/PETUNJUK_MENCOBA.md). Alur di bawah memakai dataset bawaan `DEMO-*` untuk berlatih kalibrasi manual; klik **Muat ulang demo** sebelum mengikutinya.

## Persiapan sebelum presentasi

1. Buka folder `C:\xampp\htdocs\dashboardmetnum` dan klik dua kali **JALANKAN_DASHBOARD.bat**.
2. Setelah pembaruan source/config, hentikan server lama dengan **Ctrl+C**, mulai kembali, lalu tekan **Ctrl+F5** pada browser. Simpan pekerjaan lebih dahulu karena restart/refresh dapat memulai sesi baru.
3. Buka **Ringkasan** dan gunakan **Data Demo**. Muat ulang dataset demo jika hasil sesi sebelumnya masih aktif.
4. Buka **Filter Pengujian** pada sidebar, pilih `DEMO-01` dan `DEMO-02`, serta Motor `1`. Pada **Pengaturan tambahan**, gunakan rentang waktu penuh dan **Kondisi respons → Semua sampel**.
5. Siapkan identitas peneliti dan keterangan bahwa konfigurasi motor/ESC pada presentasi ini merupakan contoh simulasi.
6. Jangan memuat sesi dari Simulasi Motor sebelum demo utama selesai, karena pemuatan mengganti dataset dan menghapus model aktif.

Tombol **Unduh Panduan Demo** di Ringkasan mengunduh dokumen ini. Kartu **Mulai Cepat** di bagian bawah Ringkasan dapat dipakai sebagai pengingat langkah. Gunakan panduan pada root proyek; `.backups` berisi arsip versi lama.

Header mempunyai **Terang/Gelap** dan **Cari menu**. Pergantian memakai tombol tema tidak memerlukan restart dan mempertahankan dataset serta model sesi aktif. Ini berbeda dari hard refresh pada langkah persiapan. Pilihan warna mengikuti preferensi native browser masing-masing pengunjung.

## Alur utama sekitar enam menit

| Waktu | Tindakan | Hal yang dijelaskan |
| --- | --- | --- |
| 00:00–00:45 | Ringkasan, Data Demo, tunjukkan KPI dan label simulasi | Tujuan aplikasi dan parameter yang diamati |
| 00:45–02:00 | Perhitungan → Regresi RPM, kalibrasi DEMO-01 | Model manual dan pemisahan sesi validasi |
| 02:00–02:20 | Klik Terang lalu Gelap pada header | Dua tampilan, model yang sudah dibuat tetap tersedia |
| 02:20–03:15 | Perhitungan → Energi Listrik | Daya, Trapezoidal, dan interval valid |
| 03:15–04:30 | Evaluasi, lalu cek Steady-state | Error prediksi serta kondisi model dinilai |
| 04:30–05:10 | Grafik dan Interpretasi | Pembacaan kurva dan batas kesimpulan |
| 05:10–06:25 | Laporan, buat dan unduh PDF | Dokumentasi hasil yang dapat ditelusuri |

Jika waktu hanya lima menit, persingkat bagian Grafik dan Interpretasi. Jangan melewati penjelasan simulasi, pemisahan sesi, dan batas interpretasi energi.

## 1. Ringkasan: pembukaan

**Klik:** **Ringkasan → Ringkasan**, sumber **Data Demo**.

**Ucapkan:**

> Aplikasi ini mengevaluasi hubungan perintah throttle dengan RPM serta konsumsi energi listrik motor BLDC. Data yang digunakan pada demo ini berasal dari simulator, sehingga tidak saya sajikan sebagai hasil uji motor nyata.

Tunjukkan RPM, daya, energi teramati, jumlah sampel, dan grafik waktu. Jangan membaca nilai yang belum terlihat pada layar atau menyebut angka simulasi sebagai spesifikasi hardware.

## 2. Regresi RPM: buat model

**Klik:** **Perhitungan → Regresi RPM**. Pilih motor `1`, gunakan `DEMO-01` saja untuk kalibrasi, lalu **Hitung & Simpan Model**.

**Ucapkan:**

> Model menggunakan persamaan RPM sama dengan a kali throttle ditambah b. Koefisien dihitung dengan Least Squares manual. NumPy dipakai untuk memeriksa implementasi, bukan menggantikan algoritma utama.

Tunjukkan persamaan, jumlah sampel, dan grafik. Masukkan satu nilai throttle di dalam rentang kalibrasi untuk memperlihatkan prediksi.

**Lanjutkan:**

> DEMO-01 digunakan untuk menyusun model, sedangkan DEMO-02 ditahan untuk validasi. Keduanya merupakan sesi berbeda; saya tidak membagi sampel berdekatan secara acak.

Biarkan kedua sesi tetap dipilih di sidebar. Jangan memakai `DEMO-02` sekaligus sebagai data kalibrasi jika ingin memperlihatkan validasi independen.

### Tunjukkan dua tampilan setelah model selesai

Klik **Terang**, kemudian **Gelap** pada header. Perlihatkan bahwa persamaan dan data tetap ada. Anda boleh kembali ke mode yang paling jelas pada proyektor.

**Ucapkan:**

> Tampilan dapat diganti sesuai kenyamanan tanpa memuat ulang dataset atau menghitung model ulang. Pilihan ini juga menyesuaikan form, tabel, dan grafik untuk browser pengunjung tersebut.

Jangan memakai Ctrl+F5 untuk bagian ini; gunakan tombol tema. Bila ingin memperlihatkan navigasi cepat, ketik **Evaluasi** pada **Cari menu** dan pilih hasilnya. Selesaikan bagian energi terlebih dahulu bila masih mengikuti urutan tabel.

## 3. Energi Listrik: telusuri konsumsi

**Klik:** tab **Energi Listrik**. Pastikan **Kondisi respons → Semua sampel** dan rentang waktu penuh.

**Ucapkan:**

> Daya dihitung dari tegangan dikali arus. Energi setiap interval dihitung dengan luas trapesium menggunakan selisih waktu sebenarnya. Karena itu jarak waktu tidak harus seragam.

Tunjukkan energi joule/Wh, grafik daya dan energi. Buka **Lihat kontribusi energi tiap interval** untuk menampilkan tabel interval, lalu perlihatkan pembanding NumPy.

**Lanjutkan:**

> Data kosong dan gap yang terlalu besar tidak diisi dengan angka buatan. Energi adalah subtotal interval valid yang tercakup. Kesamaan terhadap NumPy memverifikasi kode, bukan akurasi sensor.

## 4. Evaluasi: nilai pada sesi berbeda

**Klik:** **Evaluasi**. Tunjukkan sesi validasi `DEMO-02`, RMSE, MAE, R², serta residual yang benar-benar muncul.

**Ucapkan:**

> RMSE dan MAE menggambarkan besar error RPM. Residual adalah RPM aktual dikurangi prediksi. Saya membaca nilainya bersama grafik, jumlah sampel, dan kondisi pengujian, bukan menyatakan akurat hanya dari satu metrik.

Untuk menjelaskan kondisi stabil, buka **Filter Pengujian → Pengaturan tambahan → Kondisi respons → Steady-state**. Perlihatkan bahwa cakupan sampel dan metrik dapat berubah.

**Lanjutkan:**

> Model ini menggambarkan hubungan statis. Saya juga dapat menilainya khusus pada kondisi stabil. Filter ini mengurangi data dan interval yang dianalisis.

**Wajib setelah itu:** kembalikan ke **Semua sampel** sebelum kembali memperlihatkan energi seluruh rekaman atau membuat laporan utuh.

## 5. Grafik dan Interpretasi: jelaskan temuan

**Klik:** **Grafik**, pilih kurva RPM, daya, energi, dan/atau residual. Demonstrasikan hover atau zoom singkat. Kemudian buka **Interpretasi**.

**Ucapkan:**

> Kurva membantu memeriksa hubungan throttle, putaran, dan konsumsi listrik. Pembahasan di halaman Interpretasi berasal dari perhitungan dataset aktif. Energi listrik input ESC tidak langsung menjadi ukuran efisiensi mekanik; penilaian efisiensi memerlukan data mekanik seperti torsi.

Jika ditanya tentang penerbangan:

> Pengujian tanpa propeller tidak mewakili beban aerodinamika saat terbang. Hasil ini tidak langsung membuktikan thrust atau kemampuan angkat.

Jelaskan hanya temuan yang benar-benar ditampilkan. Jangan menyiapkan klaim seperti “paling efisien” atau “akurasi sekian persen” tanpa data yang mendukung.

## 6. Laporan: tutup dengan hasil yang bisa disimpan

**Klik:** **Laporan**. Isi identitas dan tulis konfigurasi sebagai simulasi bila memang hanya memakai demo. Klik **Buat Laporan PDF**, kemudian **Unduh Laporan PDF**.

**Ucapkan:**

> Laporan menggabungkan identitas, ringkasan dataset, metode, hasil perhitungan, evaluasi, dan grafik. Status simulasi tetap dicantumkan. CSV dan model JSON juga dapat disimpan agar analisis dapat dibuka kembali.

Jika ingin menunjukkan isi PDF, buka file yang baru diunduh dan tunjukkan judul, label simulasi, satu hasil, dan satu grafik. Jangan menghabiskan waktu membaca semua halaman.

## Opsional setelah demo utama: simulator bergerak

Tambahkan sekitar satu hingga dua menit jika diperlukan.

1. Buka **Ringkasan → Simulasi Motor**.
2. Atur throttle virtual dan durasi pendek yang sesuai waktu presentasi.
3. Klik **Mulai Simulasi**, ubah throttle beberapa kali, lalu **Hentikan Simulasi** atau tunggu selesai.
4. Tunjukkan pembaruan RPM dan daya serta unduhan CSV.

**Ucapkan:**

> Bagian ini menunjukkan respons simulator terhadap perubahan perintah. Pencatatan berlangsung pada worker terpisah dari refresh tampilan. Tidak ada perintah dikirim ke hardware.

Anda boleh memakai rekaman untuk analisis setelah presentasi utama selesai. Memuatnya mengganti dataset dan menghapus model sebelumnya. Satu throttle konstan tidak cukup untuk kalibrasi regresi; validasi juga membutuhkan sesi pengulangan terpisah.

## Jika ada kendala saat presentasi

| Kendala | Tindakan cepat |
| --- | --- |
| Grafik kosong | Periksa sesi, motor, rentang waktu, dan filter respons. |
| Tidak ada metrik validasi | Pastikan DEMO-02 tetap dipilih di sidebar dan tidak dipakai kalibrasi. |
| Model hilang | Dataset mungkin baru dimuat; kalibrasi DEMO-01 kembali. |
| PDF dinyatakan usang | Buat PDF kembali setelah perubahan filter/model. |
| Ingin warna lebih jelas | Gunakan Terang atau Gelap pada header; tidak perlu restart atau memuat data ulang. |
| Kontrol masih versi lama | Simpan pekerjaan, hentikan server lama, mulai ulang proyek mandiri, lalu Ctrl+F5. |
| Filter tidak terlihat | Buka Filter Pengujian pada sidebar. |
| Browser tidak terbuka | Salin URL yang dicetak terminal; jangan tutup jendela server. |

Demo ini menjelaskan kemampuan software pada data simulasi. Tidak menyatakan motor nyata, ArduPilot SITL, atau deployment publik sudah diuji. Langkah publikasi tersedia pada [DEPLOYMENT.md](DEPLOYMENT.md).
