# ArduPilot dan local test bench

Kendali motor hanya berjalan dalam proses Python lokal. Tidak ada REST API, endpoint publik, auto-arm, RC override, perubahan parameter keselamatan, atau percobaan ulang perintah motor otomatis. Cloud Mode tidak membuka COM/USB laptop pengguna. Backend memakai `MAV_CMD_DO_MOTOR_TEST` resmi dan menerima keputusan firmware melalui ACK.

**Status implementasi:** driver dan state machine tersedia, dengan pengujian transport palsu. Keberhasilan pada flight controller nyata atau SITL tidak diklaim sebelum sesi tersebut benar-benar dijalankan dan dicatat. Versi firmware, sensor, dukungan board dan pemetaan motor wajib diverifikasi di lokasi.

## Prasyarat fisik dan konfigurasi

1. Lepas seluruh propeller. Pasang motor kuat pada dudukan. Pastikan operator berada di tempat dan dapat segera memutus suplai motor melalui pemutus daya fisik.
2. Konfigurasikan board, frame, ESC, RC dan sensor melalui alat resmi ArduPilot. Flight controller harus disarmed; aplikasi tidak menjalankan perintah ARM.
3. Catat versi ArduCopter, susunan urutan Motor Test, nomor output, parameter `SERVOx_FUNCTION`, serta pemetaan ESC telemetry. Nomor motor Motor Test tidak boleh diasumsikan sama dengan label konektor output.
4. Aktifkan telemetry RPM dan, bila tersedia, telemetry listrik ESC menggunakan konfigurasi yang sesuai hardware. Backend mendukung `ESC_STATUS`, `ESC_TELEMETRY_1_TO_4` dan kelompok berikutnya. Aliran pesan harus sudah dikonfigurasi pada flight controller/GCS; backend tidak mengubah parameter board.
5. `RPM.rpm1` hanya dipakai jika operator menetapkan `BLDC_RPM_MOTOR_ID`. Nilai tersebut memetakan satu sensor RPM ke satu instance motor. Bawaan tidak mengasumsikan pemetaan ini.
6. Tegangan/arus battery monitor yang dipakai sebagai fallback selalu diberi sumber `BATTERY_STATUS[0] (seluruh sistem, bukan arus ESC individual)`. Backend tidak memasangkan tegangan ESC dengan arus baterai. Sensor yang hilang tetap kosong, bukan angka nol buatan.

`AUTOPILOT_VERSION`, heartbeat dari target system/component yang dikonfigurasi, tipe multicopter ArduPilot, kondisi disarmed, dan RPM motor yang segar diperlukan sebelum READY. Dukungan perintah bergantung pada firmware. Konfirmasi operator `firmware_verified` berarti operator sudah memeriksa dokumentasi versi yang terhubung; ACK `UNSUPPORTED`/penolakan tidak boleh dilewati.

**Pemetaan eksplisit wajib:** `BLDC_ESC_MOTOR_MAP` memakai `indeks_ESC:urutan_Motor_Test`. Indeks ESC dimulai dari nol untuk `ESC_STATUS`; kelompok `ESC_TELEMETRY_1_TO_4` juga dinormalisasi ke indeks 0–3. Contoh `0:1,1:3` berarti ESC indeks 0 dipetakan ke Motor Test urutan 1 dan ESC indeks 1 ke urutan 3. Contoh ini bukan konfigurasi universal. Cocokkan frame dan wiring, lalu verifikasi di SITL dan bench dengan prosedur resmi. Pemetaan bawaan kosong: backend mengabaikan ESC yang tidak dipetakan dan tidak dapat READY dari sensor tersebut. Setiap indeks dan target harus unik. `motor_id` pada CSV adalah urutan Motor Test; `esc_index` menyimpan indeks sumber asli, dengan `sensor_source`, `voltage_source` dan `current_source` tetap dicatat.

## Instalasi dan menjalankan lokal (PowerShell)

```powershell
cd C:\xampp\htdocs\dashboardmetnum
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-local.txt
$env:BLDC_MODE = 'local'
$env:BLDC_ENABLE_HARDWARE = '0'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Mulailah dengan hardware disabled. Pastikan port yang dipilih tidak sedang dipegang Mission Planner. Endpoint yang diterima adalah `COM3` (sesuaikan), `/dev/ttyUSB0`, `/dev/ttyACM0` atau `udpin:127.0.0.1:14551`/`udpout:127.0.0.1:14550`. IP jaringan, `0.0.0.0`, TCP remote dan port di luar loopback ditolak. Jangan memasang reverse proxy, tunnel atau port forwarding di depan local test bench.

## Kualifikasi simulasi dan SITL

Tes transport palsu tidak membuka koneksi:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_backend.py -q
```

Jalankan ArduCopter SITL pada mesin pengembangan mengikuti [panduan resmi SITL](https://ardupilot.org/dev/docs/sitl-simulator-software-in-the-loop.html). Windows dapat memakai WSL sesuai panduan ArduPilot. Dengan MAVProxy, arahkan satu keluaran ke port lokal harness:

```text
output add 127.0.0.1:14551
```

Pastikan endpoint tersebut hanya simulasi. Harness secara bawaan hanya membaca discovery; ia tidak mengirim perintah motor:

```powershell
.\.venv\Scripts\python.exe scripts/sitl_check.py --endpoint udpin:127.0.0.1:14551
```

Untuk menguji satu perintah 1% selama 1 detik, ACK, timeout backend/firmware dan pencatatan, operator dapat menjalankan:

```powershell
.\.venv\Scripts\python.exe scripts/sitl_check.py --endpoint udpin:127.0.0.1:14551 --esc-map '0:1' --exercise --confirm-sitl
```

Harness tetap memakai pemeriksaan normal. Jika versi firmware atau RPM ESC tidak tersedia pada model SITL yang dipakai, uji ditolak. Beberapa konfigurasi SITL standar tidak menerbitkan ESC telemetry; konfigurasikan model/sensor simulasi yang mendukungnya terlebih dahulu. Harness tidak membuat sensor palsu untuk meloloskan gate. Catat versi SITL, konfigurasi, hasil ACK, timeout, fault ketika heartbeat hilang, penolakan pemeriksaan operator, dan file sesi. Discovery read-only tidak sama dengan kualifikasi actuation.

Setelah seluruh pemeriksaan simulasi dan inspeksi lokal selesai, konfigurasi berikut merupakan pernyataan manual operator, bukan sertifikasi otomatis:

```powershell
$env:BLDC_SITL_QUALIFIED = '1'
$env:BLDC_ENABLE_HARDWARE = '1'
$env:BLDC_TARGET_SYSTEM = '1'
$env:BLDC_TARGET_COMPONENT = '1'
$env:BLDC_ESC_MOTOR_MAP = '0:1'  # contoh: ganti sesuai pemetaan yang benar-benar diverifikasi
$env:BLDC_MAX_THROTTLE_PCT = '15'
$env:BLDC_MAX_DURATION_S = '10'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Backend membaca alamat server Streamlit yang sebenarnya. Tanpa alamat loopback eksplisit, kendali tetap ditolak walaupun variabel enable aktif. Input default UI 5% dan 3 detik. Batas maksimum konfigurasi 30% dan 30 detik; pilih batas yang lebih rendah sesuai hardware. Nilai persentase perintah bukan pengukuran PWM aktual atau daya mekanik.

## Prosedur setiap uji

1. Pada **Ringkasan → Uji Motor Lokal**, klik **Hubungkan**; tunggu heartbeat, firmware dan RPM yang segar. Pilih satu motor dan verifikasi mapping.
2. Lengkapi enam konfirmasi: propeller dilepas, dudukan aman, operator hadir, pemutus daya tersedia, mapping diverifikasi dan firmware didukung. Prepare berlaku satu kali selama 30 detik.
3. Klik **Mulai Uji Motor** secara sadar. Backend memvalidasi ulang dan menghabiskan konfirmasi sebelum mengirim satu COMMAND_LONG. Reload halaman tidak mengirim ulang perintah.
4. State bergerak `DISCONNECTED → CONNECTED → READY → RUNNING → STOPPING → COMPLETE`. Kesalahan memasuki FAULT. Data dicatat thread independen ke `data/live/<session_id>.csv`, bukan bergantung refresh Streamlit.
5. Firmware menerima timeout terbatas di parameter 4. Watchdog lokal meminta stop tambahan saat durasi tercapai. Timeout=0 mengikuti implementasi ArduCopter yang mengakhiri test pada siklus berikutnya. ACK stop hanya penerimaan perintah; COMPLETE juga memerlukan RPM segar di bawah 50 RPM. Pastikan berhenti secara visual.
6. Jika heartbeat/sensor hilang atau ACK tidak diterima, backend tidak mengulang perintah dan tidak reconnect otomatis. Status motor belum diketahui; gunakan pemutus daya fisik bila perlu. Putusnya MAVLink tidak membuktikan motor berhenti. Setelah fault, inspeksi dan sambungkan ulang sebelum uji baru.

Satu lease pada proses Python melarang uji motor bertumpang tindih dari beberapa tab/sesi browser atau controller. Lease hanya dilepas dini setelah ACK stop dan RPM rendah dari **sampel baru motor terpilih**; paket ESC lain tidak dapat mengonfirmasi stop memakai cache. Setelah fault/disconnect, lease tetap ditahan setidaknya sampai durasi perintah asal + batas ACK + margin 1 detik; pengiriman stop yang masih berlangsung dapat memperpanjang reservasi. Sesi lama tidak boleh mengirim perintah stop ketika lease sesi baru aktif. Ini merupakan pembatas proses, bukan mekanisme koordinasi antarproses: jalankan hanya satu server test bench dan satu layanan pengendali pada komputer tersebut.

Software stop merupakan perlindungan tambahan. Penerapan Motor Test dan lifecycle internal output/failsafe bergantung pada versi firmware; backend tidak mengubah failsafe atau konfigurasi board. Pelajari implementasi resmi versi board Anda dan jangan mengandalkan koneksi GCS sebagai pemutus daya motor.

## Asal dokumentasi protokol

- [MAVLink Common: MAV_CMD_DO_MOTOR_TEST](https://mavlink.io/en/messages/common.html#MAV_CMD_DO_MOTOR_TEST): parameter instance, tipe throttle, timeout, jumlah motor, urutan.
- [ArduCopter motor_test.cpp](https://github.com/ArduPilot/ardupilot/blob/master/ArduCopter/motor_test.cpp): pemeriksaan firmware, durasi timeout dan penghentian Motor Test. Cabang master dapat berubah; cocokkan tag dengan versi board Anda.
- [MAVLink command protocol](https://mavlink.io/en/services/command.html): ACK dan hasil perintah.
- [MAVLink ESC_STATUS](https://mavlink.io/en/messages/common.html#ESC_STATUS): RPM, V dan A per ESC serta sumber timestamp.
- [ArduPilot ESC telemetry](https://ardupilot.org/copter/docs/common-esc-telemetry.html): dukungan sensor dan konfigurasi hardware.

## Verifikasi satuan putaran

Pastikan RPM telemetri sudah merupakan RPM poros mekanik. Pada jalur ESC yang memakai konfigurasi BLHeli/DShot, parameter `SERVO_BLH_POLES` harus sesuai jumlah kutub magnet motor agar firmware dapat menghitung RPM poros dari putaran medan listrik. Jangan menganggap nilai default sesuai untuk setiap motor dan jangan mengonversi ulang data yang sudah dikoreksi firmware. Aplikasi tidak mengubah parameter ini otomatis. Rujuk [ESC Telemetry ArduPilot](https://ardupilot.org/copter/docs/common-esc-telemetry.html).

Impor CSV menyediakan pilihan RPM mekanik, rad/s mekanik, atau eRPM listrik. Untuk eRPM, masukkan **pasangan kutub**, yaitu jumlah kutub dibagi dua, sesuai motor yang digunakan. Informasi satuan sumber dan jumlah pasangan kutub ikut dicatat pada dataset yang diproses.
