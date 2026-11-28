@echo off
setlocal
cd /d "%~dp0"
set "BLDC_MODE=cloud"
set "BLDC_ENABLE_HARDWARE=0"
if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment belum tersedia.
    echo Ikuti PANDUAN_PENGGUNAAN_DAN_DEPLOY.md untuk memasang aplikasi.
    pause
    exit /b 1
)
echo Menjalankan PrototypePerformance pada http://127.0.0.1:8501
echo Biarkan jendela ini terbuka. Tekan Ctrl+C untuk menghentikan server.
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless false
if errorlevel 1 pause
