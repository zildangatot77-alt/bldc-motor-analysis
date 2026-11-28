# Catatan verifikasi implementasi

Catatan awal: **16 November 2026**. Verifikasi terbaru: **27 November 2026 (Asia/Jakarta)**.

## Lingkungan yang benar-benar diperiksa

- Windows, interpreter virtual environment Python **3.13.0**.
- Streamlit **1.67.0**, Pandas **2.3.3**, NumPy **2.5.5**.
- Plotly **6.9.0**, ReportLab **4.5.1**, Pytest **9.2.0**.
- `python -m pip check`: **No broken requirements found**.
- Seluruh modul aplikasi berhasil dikompilasi dengan `compileall`.
- Server Streamlit di `127.0.0.1:8501` berhasil dimulai. Halaman utama dan endpoint health merespons **HTTP 200**; health mengembalikan `ok`.

## Cakupan pengujian otomatis

Jalankan dari folder `dashboardmetnum`:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Suite menguji rumus manual dan NumPy, integral analitik/nonuniform, kualitas data, pemetaan CSV, sinkronisasi clock, identitas sensor, simulator, SQLite, PDF, impor model, konversi satuan, penolakan cloud, ACK, timeout, pemetaan motor eksplisit, dan pencegahan uji yang bertumpang tindih.

Hasil pada versi sebelumnya: **138 passed in 90.27s (0:01:30)**. Lihat hasil terbaru di bawah.

Streamlit AppTest memeriksa landing, tujuh menu, kalibrasi dan sesi validasi terpisah, delapan grafik, ekspor PDF, filter kosong, isolasi pengunjung, laporan usang, serta konsistensi batas gap integrasi antar halaman. Smoke check tambahan memverifikasi tombol sumber Offline CSV benar-benar membuka Data Management.

Batas gap integrasi disimpan terpisah dari state widget. Nilai tersebut berlaku untuk ringkasan, grafik, evaluasi, interpretasi, CSV hasil pengolahan, dan PDF; mengubahnya membuat laporan lama perlu disusun ulang.

## Batas bukti

Alur UI diperiksa dengan AppTest. Pemeriksaan visual Chrome headless juga dilakukan untuk pembaruan tema, tabel, grafik, dan ukuran mobile; rincian terbaru dicatat di bawah. Respons HTTP dan pengujian alur UI diperiksa secara terpisah.

Transport telemetri dalam unit test adalah fake transport. **ArduPilot SITL sungguhan, port COM/USB, firmware, ESC, sensor, pemutus daya, dan motor fisik belum diuji.** Harness SITL disediakan di `scripts/sitl_check.py`; kelulusan tes software tidak mengaktifkan hardware otomatis.

**GitHub push dan deployment publik belum dilakukan.** Git tidak tersedia pada PATH saat pengerjaan; tidak ada repository tujuan atau credential hosting yang diberikan. Panduan tersedia di `DEPLOYMENT.md`. Workflow CI Python 3.11/3.13 telah disiapkan tetapi belum dijalankan pada GitHub Actions. Python 3.11 belum diuji langsung pada mesin ini.

Semua dataset contoh berasal dari simulator deterministik dan diberi label `DEMO / SIMULASI`; tidak ada hasil uji motor nyata yang dikarang. Backend hardware hanya dapat diaktifkan dengan konfigurasi lokal eksplisit, listener loopback, kualifikasi SITL, pemetaan sensor, dan konfirmasi operator.

## Verifikasi folder mandiri

Seluruh pengujian dijalankan ulang dari C:\xampp\htdocs\dashboardmetnum memakai interpreter .venv di folder tersebut. Environment dibuat baru menggunakan Python 3.13. Dependency dipasang dari wheel cache lokal; pip check tidak menemukan konflik. Source diverifikasi SHA256 saat disalin. Hasil: 135 passed in 64.63s (0:01:04). Halaman utama dan endpoint health server mandiri merespons HTTP 200.

Aplikasi langsung membuka Overview; halaman pengenalan tetap tersedia melalui sidebar atau ?view=welcome. Konfigurasi pytest.ini menempatkan direktori sementara pengujian pada .pytest-tmp di dalam proyek untuk menghindari konflik izin folder temp Windows. Folder tersebut hanya untuk artefak tes dan diabaikan Git.

## Pembaruan tema terang dan navigasi, 17 November 2026

Tema Streamlit, CSS, grafik Plotly dan ilustrasi memakai latar terang dengan teks navy serta aksen biru/teal. Menu menjadi Ringkasan, Data Uji, Perhitungan, Grafik, Evaluasi, Interpretasi, dan Laporan. Panduan Mulai Cepat serta dokumen demo presentasi ditambahkan. Tampilan desktop/mobile dan halaman pengenalan diperiksa melalui Chrome headless pada server lokal sebelum penerapan; latar dashboard terverifikasi rgb(245, 247, 251). Ilustrasi SVG ditampilkan sebagai image agar tidak dihapus sanitasi HTML.

Hasil seluruh tes dari folder mandiri sesudah perubahan: 138 passed in 90.27s (0:01:30). Pengujian navigasi juga memeriksa pemeliharaan dataset/model dan migrasi label sesi lama. Publikasi online dan pengujian hardware nyata belum dijalankan.


## Pembaruan paket simulasi dan dua tema, 23 November 2026

Seluruh suite dijalankan dari folder mandiri `C:\xampp\htdocs\dashboardmetnum`
memakai `.venv` proyek tersebut. Hasil: **150 passed in 151.19s (0:02:31)**, tanpa kegagalan.
Sebelum pemasangan, suite pada staging juga lulus 150 tes. Penyalinan 36
berkas terpilih diverifikasi SHA256 dan berkas lama dicadangkan di `.backups`.

Paket memuat delapan CSV berlabel simulasi, manifest, petunjuk, dan ZIP.
Dataset utama memuat 1.400 sampel: SIM-01 dikalibrasi otomatis dari kondisi
stabil, SIM-02 tetap menjadi validasi terpisah. Tes memeriksa reproducibility
seed, provenance, dua motor, clock bersama, duplicate/invalid/gap, daya saja
tanpa RPM buatan, regresi manual dibanding NumPy, dan energi tanpa jembatan
antar sesi. AppTest tambahan mencoba tombol demo, seluruh tujuh menu, PDF,
pemuatan skenario, penghapusan model lama, dan peringatan kualitas data.

Chrome headless memeriksa desktop 1500 x 1100 serta ukuran mobile 390 x 844:
tema terang/gelap, warna Plotly, tabel native, dan preferensi gelap setelah
reload. Persamaan model tetap sama setelah tombol tema digunakan. Menu
native tertutup setelah pergantian tanpa pesan gagal; tidak ada overflow
horizontal pada ukuran mobile yang diuji. Pemeriksaan ini memakai source
staging yang kemudian diverifikasi sama dengan berkas pada folder mandiri.

Server hasil pemasangan di `127.0.0.1:8513` merespons HTTP 200 pada halaman
utama dan `/_stcore/health` (isi `ok`). `pip check` mengembalikan
`No broken requirements found`. Server uji dihentikan setelah pemeriksaan.

Seluruh data paket adalah **DEMO DATA — NOT MEASURED**. Pengujian ini tidak
mengklaim pengukuran hardware, SITL nyata, GitHub push, atau deployment publik.

## Skrip PowerShell deployment, 27 November 2026

Ditambahkan `scripts/DEPLOY_GITHUB_STREAMLIT.ps1` dan helper
`scripts/deploy_preflight.py`. Mode default memeriksa proyek tanpa login,
commit, pembuatan repository, atau push. Mode `-Publish` disediakan untuk
dijalankan pengguna setelah membaca panduan dan menyelesaikan login web GitHub.
Pembuatan aplikasi Streamlit tetap melalui formulir hosting resmi.

Skrip benar-benar dijalankan dengan Windows PowerShell pada mode pemeriksaan,
termasuk `pip check`, pemeriksaan paket/tema/daftar file, dan seluruh suite:
**158 passed, 1 skipped in 122.50s (0:02:02)**. Satu tes symlink dilewati
karena izin pembuatan symlink Windows. Tes batas berkas publik, penolakan
runtime/credentials/path keluar, konfigurasi cloud, dan kelengkapan CSV lulus.

Parser PowerShell menerima skrip tanpa kesalahan sintaks. Tiga pemeriksaan
tambahan pada Windows PowerShell menguji penerusan stdout sukses, penanganan
exit gagal, dan probe nonzero yang diharapkan. Preflight memilih 97 berkas
source/demo; berkas runtime dan arsip tidak dimasukkan.

Git dan GitHub CLI belum dipasang pada mesin ini ketika pemeriksaan dilakukan.
Cabang instalasi, login akun, pembuatan repository, push, otorisasi hosting,
serta URL publik belum dijalankan atau diverifikasi. Kelulusan pemeriksaan
lokal bukan bukti bahwa dashboard sudah online.
