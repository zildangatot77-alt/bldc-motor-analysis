"""Short, task-oriented guidance available without leaving the dashboard."""
from pathlib import Path
import streamlit as st
from components.runtime import navigate_to


def render_quick_start():
    with st.expander("Mulai Cepat",expanded=False):
        steps=[
            ("01","Siapkan data","Data demo sudah siap. Unggah CSV untuk memakai pengukuran sendiri.","Buka Data Uji","Data Uji"),
            ("02","Hitung model","Pilih sesi kalibrasi, lalu hitung hubungan throttle dan RPM.","Buka Perhitungan","Perhitungan"),
            ("03","Lihat hasil","Bandingkan kurva RPM, daya, dan energi tiap sesi.","Buka Grafik","Grafik"),
            ("04","Simpan laporan","Lengkapi identitas eksperimen dan unduh laporan PDF.","Buka Laporan","Laporan"),
        ]
        for column,(number,title,description,label,destination) in zip(st.columns(4,gap="small"),steps):
            with column:
                st.caption(f"LANGKAH {number}")
                st.markdown(f"**{title}**")
                st.caption(description)
                st.button(label,key=f"quick_{number}",on_click=navigate_to,args=(destination,),width="stretch")
    with st.expander("Panduan Penggunaan & Demo"):
        st.markdown("**Demo pertama:** klik **Coba Demo Lengkap** pada Ringkasan. Model otomatis memakai **SIM-01**, sedangkan **SIM-02** menjadi validasi. Buka **Evaluasi** dan unduh PDF melalui **Laporan**. Untuk latihan manual dengan **DEMO-01/DEMO-02**, klik **Muat ulang demo** dahulu.\n\n**Istilah singkat:** RPM adalah putaran per menit; throttle adalah persentase perintah motor; Wh adalah energi listrik. RMSE adalah ukuran kesalahan prediksi dalam satuan RPM.")
        documents=[("Unduh Panduan Penggunaan","PANDUAN_PENGGUNAAN_DAN_DEPLOY.md"),("Unduh Panduan Demo","PANDUAN_DEMO.md"),("Unduh Panduan Deployment","DEPLOYMENT.md")]
        for column,(label,filename) in zip(st.columns(3),documents):
            path=Path(__file__).resolve().parents[1]/filename
            if path.exists():
                column.download_button(label,path.read_bytes(),filename,"text/markdown",key=f"guide_{filename}",width="stretch")
