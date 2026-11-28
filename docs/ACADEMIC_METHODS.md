# Metode numerik dan batas interpretasi

## 1. Regresi linier Least Squares manual

Model pada rentang eksperimen adalah `y_hat = a x + b`, dengan `x = throttle_command_pct` dan `y = rpm`. Tujuan Least Squares adalah meminimalkan `SUM((y_i - a x_i - b)^2)`.

```text
D = n SUM(x_i^2) - [SUM(x_i)]^2
a = [n SUM(x_i y_i) - SUM(x_i) SUM(y_i)] / D
b = mean(y) - a mean(x)
```

Implementasi menghitung jumlah serta koefisien sendiri. NumPy dipakai sebagai pembanding hasil, bukan algoritma utama. Data kosong, kurang dari dua titik, nilai nonfinite, atau throttle konstan tidak menghasilkan model yang sah. Koefisien dan metadata kalibrasi harus dibaca bersama jumlah sampel, rentang throttle, motor, sesi, dan status simulasi.

Pilih sampel steady-state setelah respons transien mereda. Sampel berurutan memiliki korelasi temporal, sehingga pembagian acak baris dapat membuat metrik terlalu optimistis. Gunakan sesi/pengulangan yang berbeda untuk kalibrasi dan validasi. Bila hanya ada satu sesi, tampilkan evaluasi fit dan jangan menyebutnya validasi independen. Model linier empiris tidak otomatis berlaku pada throttle di luar rentang kalibrasi, tegangan baterai lain, ESC lain, atau beban propeller lain.

## 2. Evaluasi regresi

```text
residual_i = y_i - y_hat_i
RMSE = sqrt(mean(residual_i^2))
MAE = mean(abs(residual_i))
R_squared = 1 - SUM(residual_i^2) / SUM((y_i - mean(y))^2)
MAPE_pct = mean(abs(residual_i / y_i)) * 100, hanya untuk y_i != 0
```

RMSE dan MAE dinyatakan dalam RPM. R² dapat negatif pada data validasi. Untuk target konstan, R² tidak memiliki interpretasi biasa dan harus diberi keterangan. MAPE mengabaikan target nol; jumlah sampel tetap perlu diperiksa. Residual yang memiliki pola menunjukkan keterbatasan model atau kondisi uji yang berubah. Kesesuaian model dan kesalahan sensor adalah dua hal berbeda.

## 3. Integrasi Trapezoidal manual

```text
P_i = V_i * I_i                         [W]
dt_i = t_(i+1) - t_i                    [s]
E_i = 0.5 * (P_i + P_(i+1)) * dt_i     [J]
E = SUM(E_i)                            [J]
E_Wh = E / 3600                         [Wh]
```

Metode ini mendukung interval tidak seragam. Timestamp harus meningkat dalam kelompok sesi/motor. Timestamp duplikat harus diperiksa/dibersihkan; jangan menjumlah dua pengukuran waktu sama sebagai dua interval. Titik invalid, sensor hilang, batas sesi, dan gap di atas ambang tidak boleh dihubungkan diam-diam. Jika gap ditolak, hasil merupakan energi pada interval yang tercakup, bukan total energi selama seluruh waktu eksperimen. Tabel interval menunjukkan kontribusi dan peringatan sehingga perhitungan dapat ditelusuri.

Verifikasi NumPy harus memakai subset/segmen yang sama. Selisih absolut adalah `abs(E_manual - E_numpy)`; selisih relatif menggunakan `abs(E_numpy)` sebagai penyebut. Untuk referensi nol, persentase relatif tidak terdefinisi dan tidak boleh dibagi nol. Verifikasi implementasi tidak membuktikan akurasi fisik. Bandingkan energi terhadap alat independen hanya bila nilai, satuan, durasi, batas sistem, dan identitas alat benar-benar tersedia.

## 4. Penyelarasan sumber dan satuan

ArduPilot CSV dapat memakai `TimeUS`/mikrodetik, `time_boot_ms`/milidetik, atau timestamp UTC. Semua sumber dari boot flight controller yang sama harus mempertahankan titik nol clock yang sama sebelum as-of alignment. Jangan mengurangi timestamp minimum setiap file secara terpisah: offset kejadian nyata akan hilang. Sumber dari boot/perangkat berbeda memerlukan offset eksplisit atau timestamp absolut yang dapat dipertanggungjawabkan.

Pilih toleransi alignment berdasarkan sample rate sumber dan kebutuhan eksperimen. Sampel tanpa pasangan dalam toleransi tetap kosong/invalid. Jangan memakai interpolasi tanpa menjelaskan asumsi dan pengaruhnya terhadap energi. Catat throttle command sebagai perintah, bukan pengukuran putaran.

RCOU menampilkan output kanal. Persentase `(PWM - PWM_min) / (PWM_max - PWM_min) * 100` hanya boleh digunakan setelah kanal, rentang, protokol dan mapping benar dikonfirmasi. Jangan menyamakan nomor motor sequence test dengan label output board tanpa memeriksa konfigurasi frame.

Arus battery monitor mencakup komponen sistem lain. Arus ESC mengukur batas sistem yang berbeda. Grafik dan laporan harus menyebutkan asal tegangan dan arus, serta menghindari klaim daya satu motor jika yang dipakai adalah arus total baterai.

## 5. Interpretasi teknik

Interpretasi otomatis berasal dari koefisien, metrik residual, perubahan tegangan, rentang throttle, dan energi yang benar-benar dihitung. Nilai ambang adalah heuristik presentasi dan bukan standar kelulusan motor. Koefisien positif menunjukkan tren RPM naik pada rentang yang diuji; R² tinggi tidak membuktikan penyebab fisik atau akurasi sensor.

Energi listrik input rendah tidak langsung berarti efisiensi mekanik tinggi. Efisiensi memerlukan `eta = P_mechanical / P_electrical`, dengan `P_mechanical = torque_Nm * angular_velocity_rad_s`. Tanpa torsi/beban mekanik, aplikasi tidak mengklaim nilai efisiensi. Uji tanpa propeller mempunyai beban aerodinamik serta pendinginan berbeda dari kondisi terbang; hasil tidak dapat langsung digunakan sebagai prediksi performa terbang.

Semua dataset demo memakai seed tetap dan ditandai simulasi. Angka demo menguji alur aplikasi, bukan membuktikan kinerja perangkat nyata.
