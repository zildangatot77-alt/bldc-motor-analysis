# Dataset DEMO / SIMULASI

Seluruh CSV dalam folder ini merupakan data buatan, **bukan hasil pengujian motor nyata**.

- `demo_bldc.csv`: 800 sampel dari dua sesi ulangan independen dengan seed tetap.
- `demo_calibration.csv`: sesi `DEMO-01`, untuk kalibrasi model pada sampel steady-state.
- `demo_validation.csv`: sesi `DEMO-02`, untuk evaluasi sesi terpisah.
- `ardupilot_esc_example.csv`: contoh format ekspor ESC, bukan telemetri hardware.
- `ardupilot_rcou_example.csv`: contoh output PWM RCOU dengan timestamp bergeser 0,05 s untuk demonstrasi sinkronisasi.

Gunakan `time_s` dalam detik, throttle dalam persen, RPM dalam putaran/menit,
tegangan dalam volt, arus dalam ampere, daya dalam watt, dan energi dalam joule.
`TimeUS` pada contoh ArduPilot berarti mikrodetik sejak boot pada clock bersama.

Untuk contoh RCOU saja, mapping ilustratif yang digunakan adalah kanal `C1`,
minimum 1000 µs dan maksimum 2000 µs. Nilai tersebut **bukan rekomendasi
konfigurasi hardware**. Gunakan endpoint konfigurasi flight controller/ESC nyata
dan konfirmasi mapping kanal/urutan motor sebelum memakai data pengukuran.
ESC `Instance=0` pada contoh tidak otomatis sama dengan motor-test nomor 1.

Simulator memakai respons orde satu dan model arus empiris. Parameter simulator
tidak dimaksudkan untuk menggantikan identifikasi motor tertentu. Generator dapat
dipanggil dengan `adapters.simulator.generate_demo(seed=42)`.
## Paket simulasi lengkap

Gunakan [paket_simulasi/PETUNJUK_MENCOBA.md](paket_simulasi/PETUNJUK_MENCOBA.md) untuk mencoba seluruh dashboard melalui **Coba Demo Lengkap**, empat skenario, delapan CSV, dan unduhan ZIP. Semua data adalah simulasi, berlabel `DEMO DATA — NOT MEASURED`.

