# Deploy dashboard ke internet

Folder proyek: **C:\xampp\htdocs\dashboardmetnum**. Gunakan isi folder ini sebagai repository GitHub tersendiri, sehingga `app.py` berada di root repository.

Untuk cara menggunakan aplikasi, baca [panduan lengkap](PANDUAN_PENGGUNAAN_DAN_DEPLOY.md). Untuk latihan presentasi, baca [panduan demo](PANDUAN_DEMO.md).

Gunakan dokumen pada root proyek ini. Salinan dalam `.backups` adalah arsip versi terdahulu dan tidak dipakai untuk menjalankan aplikasi terbaru.

## Jalur PowerShell lengkap

Skrip tersedia di [scripts/DEPLOY_GITHUB_STREAMLIT.ps1](scripts/DEPLOY_GITHUB_STREAMLIT.ps1).
Gunakan Windows PowerShell 5.1 atau PowerShell yang lebih baru dari terminal VS Code.
Skrip memeriksa dependency, struktur aplikasi, tema, paket simulasi, dan menjalankan tes.
Dengan `-Publish`, skrip juga memasang alat yang belum tersedia jika diminta, login
GitHub lewat browser, menyiapkan repository, commit, dan push. Skrip tidak mengisi
atau mengirim formulir hosting Streamlit secara otomatis.

Pemeriksaan lokal tanpa login atau unggah:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\DEPLOY_GITHUB_STREAMLIT.ps1
```

Menyiapkan dari awal dan mengunggah source ke repository publik:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\DEPLOY_GITHUB_STREAMLIT.ps1 -Publish -InstallTools -InstallDependencies -RepoName bldc-analytics-lab -Visibility public
```

`-ExecutionPolicy Bypass` hanya berlaku pada proses PowerShell yang menjalankan
perintah ini; skrip tidak mengubah execution policy komputer secara permanen.
`-InstallTools` memakai WinGet untuk Git, GitHub CLI, dan Python 3.13 bila diperlukan.
Jika `.venv` sudah ada, environment tidak dibuat ulang. `-InstallDependencies`
menjalankan pemasangan `requirements.txt`; dependency hardware lokal tidak diperlukan.

Saat login GitHub, baca kode/perintah yang ditampilkan terminal, selesaikan login
browser dan otorisasi, kemudian kembali ke terminal. Tidak perlu memasukkan token
ke source. Login meminta scope `workflow` karena repository menyertakan GitHub Actions.
Jika identitas Git belum tersedia, skrip memakai username dan email noreply akun.
Identitas khusus dapat diberikan lewat `-GitName 'Nama Anda' -GitEmail 'email-terverifikasi'`.

Skrip mengunggah daftar source dan data simulasi yang dipilih, bukan seluruh isi
komputer. `.venv`, `.env` asli, secrets, database, log, cache, `.backups`, dan hasil
runtime dikecualikan. Periksa sendiri data pribadi yang ditempatkan dalam folder
source publik. Pemeriksaan ini bukan audit seluruh riwayat repository lama.
Skrip berhenti jika tracked files tidak sesuai daftar publik, root Git bukan folder
proyek, branch lama bukan `main`, atau `origin` berbeda dari akun/repository tujuan.
Skrip tidak melakukan force push, mengubah remote lama, atau mengganti visibilitas
repository yang sudah ada.

Setelah push, skrip mencetak koordinat repository dan membuka Streamlit Cloud:

1. Masuk ke https://share.streamlit.io/ dengan akun Anda, hubungkan GitHub jika diminta.
2. Klik **Create app**, lalu **Yup, I have an app** jika pertanyaan itu muncul.
3. Isi Repository sesuai keluaran skrip, Branch `main`, dan Main file path `app.py`.
4. Pada **Advanced settings**, pilih Python `3.13` agar sesuai environment lokal.
5. Biarkan Secrets kosong untuk demo/CSV, simpan pengaturan, lalu klik **Deploy**.
6. Tunggu build. Jika gagal, periksa log; jangan lanjut membagikan URL sebelum aplikasi berhasil dibuka.
7. Gunakan URL `.streamlit.app` yang benar-benar diberikan hosting.
8. Periksa pengaturan Sharing dan akses dari jendela privat. Repository publik
   menghasilkan aplikasi publik secara default; repository privat memerlukan
   pengaturan Sharing bila aplikasi ingin dibagikan bebas.

Ini mengikuti [alur deployment resmi Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
dan [pengaturan berbagi aplikasi](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app).
Operasi repository mengikuti [GitHub CLI](https://cli.github.com/manual/gh_repo_create),
[login web](https://cli.github.com/manual/gh_auth_login), dan
[WinGet install](https://learn.microsoft.com/en-us/windows/package-manager/winget/install).

Periksa HTTP memakai URL aktual dari hosting:

```powershell
$dashboardUrl = Read-Host 'Tempel URL HTTPS aplikasi dari Streamlit Cloud'
$dashboardUri = $null
if (![Uri]::TryCreate($dashboardUrl, [UriKind]::Absolute, [ref]$dashboardUri) -or $dashboardUri.Scheme -ne 'https' -or !$dashboardUri.Host.EndsWith('.streamlit.app')) {
    throw 'Gunakan URL HTTPS .streamlit.app yang diberikan hosting.'
}
$dashboardResponse = Invoke-WebRequest -Uri $dashboardUri.AbsoluteUri -UseBasicParsing -TimeoutSec 60
Write-Host ('HTTP status: ' + $dashboardResponse.StatusCode)
Start-Process $dashboardUri.AbsoluteUri
```

HTTP 200 merupakan pemeriksaan respons web. Coba **Coba Demo Lengkap**, tujuh menu,
tema, upload CSV, serta unduhan PDF/CSV untuk memeriksa fungsi aplikasi. Untuk video,
sebaiknya bangunkan dan periksa aplikasi sebelum mulai merekam.

Untuk mengirim pembaruan, jalankan kembali skrip yang sama dengan `-Publish`, nama
repository yang sama, dan tanpa `-InstallTools -InstallDependencies` jika tidak diperlukan.
Tes tetap dijalankan. Jika tidak ada perubahan, commit kosong dilewati.

Jika terjadi kendala:

- Git/gh belum ditemukan setelah instalasi: buka terminal baru, jalankan perintah yang sama.
- WinGet tidak tersedia: pasang App Installer dari Microsoft Store, atau pasang Git dan gh dari situs resminya.
- Python 3.13 tidak ditemukan saat membuat `.venv`: pasang Python 3.13 dengan launcher `py`, lalu buka terminal baru.
- Push workflow ditolak karena scope: jalankan `gh auth refresh -h github.com -s workflow`, lalu ulangi skrip.
- Nama repository sudah berisi commit dan belum menjadi `origin`: pilih nama repository baru; skrip tidak menggabungkan riwayat secara otomatis.
- Push non-fast-forward: periksa perubahan remote dan selesaikan sinkronisasi Git; jangan menggunakan force push sebagai langkah otomatis.
- Mode cepat `-SkipTests` tersedia untuk diagnosis, tetapi jangan memakainya sebagai bukti tes lulus.

Kode skrip dapat dibaca langsung:

```powershell
Get-Content .\scripts\DEPLOY_GITHUB_STREAMLIT.ps1
Get-Content .\scripts\deploy_preflight.py
```

## 1. Periksa aplikasi lokal

```powershell
cd C:\xampp\htdocs\dashboardmetnum
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Periksa **Ringkasan**, tombol **Terang/Gelap**, **Cari menu**, kalibrasi `DEMO-01` dengan `DEMO-02` sebagai validasi, unggah CSV, dan unduh PDF. Filter tersedia pada **Filter Pengujian** di sidebar. Pastikan data demo diberi label simulasi. Hentikan server dengan **Ctrl+C** setelah pemeriksaan.

Jika source atau konfigurasi baru belum dimuat, hentikan server lama, jalankan kembali dari folder mandiri, lalu tekan **Ctrl+F5** pada browser. Simpan pekerjaan melalui CSV/JSON/PDF terlebih dahulu karena refresh atau restart dapat memulai sesi baru. Pergantian dengan tombol **Terang/Gelap** sendiri tidak memerlukan langkah ini dan mempertahankan sesi aktif.

## 2. Siapkan GitHub

Periksa `git --version`. Jika belum dikenali, pasang [Git for Windows](https://git-scm.com/download/win), lalu buka ulang VS Code/terminal.

Login ke GitHub, pilih **New repository**, dan buat repository kosong seperti `bldc-analytics-lab`. Pilih visibilitas sesuai kebutuhan. Jangan menambahkan README atau `.gitignore` dari GitHub karena file tersebut sudah tersedia di proyek. [Panduan repository GitHub](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository).

Jalankan dari terminal proyek:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
git init
git branch -M main
git config user.name "NAMA_ANDA"
git config user.email "EMAIL_GITHUB_ANDA"
git add .
git status
```

Ganti identitas dengan milik Anda. Periksa daftar file sebelum commit. `.venv`, `.env`, `.streamlit/secrets.toml`, log, SQLite, dan data eksperimen pribadi tidak boleh ikut. `.gitignore` mengecualikan berkas runtime umum; dataset pribadi di lokasi lain tetap perlu diperiksa.

```powershell
git commit -m "Build BLDC Analytics Lab"
git remote add origin https://github.com/USERNAME/bldc-analytics-lab.git
git push -u origin main
```

Ganti URL dengan repository yang dibuat. Selesaikan login GitHub bila diminta. Setelah push, periksa bahwa root repository menampilkan `app.py`, `requirements.txt`, `.streamlit`, `components`, `views`, `core`, dan folder aplikasi lain.

Jika remote `origin` sudah tersedia, periksa `git remote -v`; tidak perlu menambahkannya ulang. Jangan melakukan force push untuk menyelesaikan konflik secara sembarang.

Pastikan folder `sample_data/paket_simulasi/` beserta delapan CSV, `manifest.json`, dan panduannya ikut di repository. Berkas publik ini diperlukan oleh **Coba Demo Lengkap**, pemilih skenario, dan unduhan ZIP pada aplikasi online. Paket berisi simulasi yang memang disiapkan untuk dibagikan.

## 3. Deploy di Streamlit Community Cloud

Buka [Streamlit Community Cloud](https://share.streamlit.io/), hubungkan GitHub, lalu klik **Create app** dan pilih aplikasi yang sudah tersedia pada repository.

| Kolom | Isi |
| --- | --- |
| Repository | `USERNAME/bldc-analytics-lab` |
| Branch | `main` |
| Main file path | `app.py` |
| Advanced settings → Python version | `3.13`, sama dengan lingkungan lokal yang disiapkan |
| Secrets | Kosong untuk demo dan analisis CSV |

Klik **Save**, lalu **Deploy**. Tunggu build dan periksa log. Aplikasi menggunakan `requirements.txt` untuk dependency cloud. Default-nya mode cloud dengan hardware nonaktif; jangan memasang flag aktivasi motor lokal pada hosting. Prosedur ini mengikuti [dokumentasi deployment Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

`requirements.txt` harus ikut di repository. Dokumentasi lokasi dependency tersedia pada [App dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

Persyaratan Streamlit minimum adalah **1.67** untuk tema native `[theme.light]`/`[theme.dark]` dan komponen v2. Jangan menurunkan batas tersebut tanpa menyesuaikan implementasi. File `.streamlit/config.toml` berisi kedua palet dan harus ikut di repository.

Setelah berhasil, buka URL yang benar-benar diberikan Streamlit. URL tersebut dapat dibagikan untuk diakses lewat laptop atau HP. `http://127.0.0.1:8501` adalah alamat lokal dan tidak dapat dijadikan tautan publik.

## 4. Periksa hasil online

- **Ringkasan** dan tujuh tombol navigasi sidebar terbuka.
- **Terang/Gelap** mengubah form, tabel, dan grafik; dataset/model aktif tetap tersedia setelah memakai tombol tema.
- **Cari menu** membuka halaman yang dipilih; **Filter Pengujian** dapat dibuka untuk memilih sesi/motor.
- **Data Demo** dapat digunakan dan jelas diberi label simulasi.
- **Perhitungan → Regresi RPM** dapat menyimpan model.
- Sesi validasi muncul di **Evaluasi**.
- Impor CSV, grafik, PDF, dan CSV unduhan berfungsi.
- Kendali motor fisik tidak aktif di cloud.

Source yang berhasil di-push belum membuktikan deployment berhasil. Jika build gagal, baca log dan perbaiki penyebabnya sebelum membagikan URL.

## 5. Perbarui aplikasi online

Setelah mengedit kode dan menjalankan tes:

```powershell
cd C:\xampp\htdocs\dashboardmetnum
git add .
git commit -m "Update dashboard"
git push origin main
```

Community Cloud memproses perubahan dari branch yang terhubung. Periksa build dan tampilan terbaru setelah pembaruan. Jika browser menyimpan tampilan lama, simpan pekerjaan lalu lakukan **Ctrl+F5**; refresh tidak dijamin mempertahankan dataset/model. Pengelolaan aplikasi dijelaskan pada [Manage your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

## 6. Penyimpanan dan hardware

Riwayat cloud berada pada sesi pengunjung dan dapat hilang setelah restart, redeploy, atau sesi berakhir. Unduh PDF, CSV, dan JSON model untuk menyimpan hasil. Database multiuser permanen serta sinkronisasi telemetri cloud belum diimplementasikan.

Motor fisik hanya diuji melalui backend lokal di komputer operator setelah konfigurasi, pemetaan sensor/motor, kualifikasi SITL, dan pemeriksaan keselamatan. Cloud tidak dapat mengakses port COM/USB laptop pengunjung. Ikuti [docs/ARDUPILOT.md](docs/ARDUPILOT.md) dan jangan mengekspos layanan pengendali lokal melalui tunnel atau port forwarding publik.

## 7. Kendala umum

| Kendala | Tindakan |
| --- | --- |
| `.venv` belum tersedia | Ikuti instalasi komputer baru pada panduan utama. |
| `ModuleNotFoundError` | Jalankan `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. |
| `git` tidak dikenali | Instal Git lalu buka terminal baru. |
| `app.py` tidak ditemukan | Gunakan folder proyek mandiri; entry point cloud adalah `app.py`. |
| Port 8501 digunakan | Tambahkan `--server.port 8502` saat menjalankan lokal. |
| Build cloud gagal | Periksa log, versi Python, dan `requirements.txt` yang sudah di-push. |
| Ingin mengganti warna | Klik Terang atau Gelap pada header; tidak perlu restart atau memuat dataset ulang. |
| Kontrol/tampilan masih versi lama | Simpan pekerjaan, hentikan server lama, jalankan ulang proyek mandiri, lalu Ctrl+F5. |
| Komponen tema tidak tersedia | Periksa Streamlit minimal 1.67 dan pasang ulang `requirements.txt` pada environment yang dipakai. |
| Tidak ada metrik validasi | Sisakan sesi yang tidak dipakai kalibrasi dan tetap pilih sesi tersebut pada sidebar. |

Deploy memerlukan akun GitHub dan Streamlit pengguna. Panduan ini bukan klaim bahwa GitHub push atau publikasi sudah dilakukan. Tes simulasi bukan pengujian hardware nyata.
