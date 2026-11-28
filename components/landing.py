from pathlib import Path
import streamlit as st
from components.theme import section_title


def launch():
    st.session_state.screen = "dashboard"
    st.query_params["view"] = "dashboard"
    st.rerun()


def render_landing():
    st.html('''<nav class="top-nav" id="home"><div class="brand"><span class="brand-mark">ϟ</span>Prototype<em>Performance</em></div><div class="nav-links"><a href="#home">Beranda</a><a href="#features">Fitur</a><a href="#workflow">Cara Kerja</a><a href="#documentation">Panduan</a><a class="nav-launch" href="?view=dashboard" target="_self">Buka Dashboard ↗</a></div></nav>''')
    left, right = st.columns([1.08, 1], gap="large", vertical_alignment="center")
    with left:
        st.html('''<div class="hero"><div class="eyebrow"><span class="status-dot"></span> BLDC ANALYTICS LAB / METODE NUMERIK</div><h1>Understand<br>Your Motor.<br><span>Measure Every<br>Performance.</span></h1><p class="hero-copy">Platform evaluasi kinerja motor BLDC dan ESC berbasis data eksperimen, telemetri ArduPilot, serta metode numerik untuk menghasilkan analisis yang akurat, interaktif, dan terukur.</p></div>''')
        a,b = st.columns([1.15,1])
        with a:
            if st.button("Buka Dashboard  ↗", type="primary", width="stretch"):
                launch()
        with b:
            st.html('<a class="hero-secondary" href="#workflow">Cara Kerja &nbsp; ↓</a>')
        st.html('<p class="hero-note">PYTHON + STREAMLIT &nbsp; / &nbsp; ARDUPILOT READY &nbsp; / &nbsp; OPEN SCIENTIFIC METHODS</p>')
    with right:
        st.image(str(Path(__file__).parent.parent / "assets/motor-lab.svg"),width="stretch")
    st.html('''<div class="spec-strip"><div class="spec"><strong>01 / Data-driven</strong><span>OFFLINE CSV + LIVE TELEMETRY</span></div><div class="spec"><strong>02 / Least Squares</strong><span>THROTTLE → RPM CHARACTERIZATION</span></div><div class="spec"><strong>03 / Trapezoidal</strong><span>ELECTRICAL ENERGY INTEGRATION</span></div><div class="spec"><strong>04 / Reproducible</strong><span>TRACEABLE METRICS + REPORTS</span></div></div>''')
    section_title("TENTANG PROYEK", "Dari putaran motor menjadi pemahaman.", "PrototypePerformance merupakan platform pengujian dan analisis performa motor BLDC drone yang mengintegrasikan pengambilan data melalui ArduPilot dengan metode regresi dan integrasi numerik. Platform ini dirancang untuk mempermudah evaluasi karakteristik throttle–RPM, konsumsi daya, energi, serta tingkat kesesuaian model numerik terhadap data pengukuran.")
    cards=[("◎","Karakteristik Motor","Menganalisis hubungan throttle dan RPM pada rentang pengujian."),("ϟ","Pemantauan Energi","Mengukur konsumsi daya dan energi listrik, interval demi interval."),("∑","Verifikasi Numerik","Membandingkan perhitungan manual dengan implementasi NumPy."),("⌁","Evaluasi Terukur","Grafik, metrik error, dan interpretasi teknik yang dapat ditelusuri.")]
    st.html('<div class="feature-grid">'+''.join(f'<article class="feature-card"><div class="feature-icon">{icon}</div><h3>{title}</h3><p>{copy}</p></article>' for icon,title,copy in cards)+'</div>')
    st.html('<div id="features"></div>')
    section_title("DIRANCANG UNTUK PENGUJIAN", "Satu laboratorium. Seluruh alur analisis.")
    features=[("01","Sumber Data Fleksibel","Impor satu atau beberapa CSV, atau jalankan demo deterministik."),("02","Telemetri ArduPilot","Antarmuka MAVLink di komputer lokal, dengan pemeriksaan operator."),("03","Regresi RPM","Least Squares manual, kalibrasi steady-state, validasi antar sesi."),("04","Energi Listrik","Trapezoidal manual untuk interval waktu yang tidak seragam."),("05","Evaluasi Kinerja","RMSE, MAE, R² dan residual dari data yang benar-benar dihitung."),("06","Grafik Interaktif","Plotly interaktif dengan filter sesi, motor, dan waktu."),("07","Laporan Otomatis","Unduh dataset CSV, model, dan laporan akademik PDF."),("08","Uji Motor Lokal","Cloud untuk analisis. Kendali hardware hanya pada bench lokal.")]
    st.html('<div class="feature-grid">'+''.join(f'<article class="feature-card"><div class="feature-icon">{icon}</div><h3>{title}</h3><p>{copy}</p></article>' for icon,title,copy in features)+'</div>')
    st.html('<div id="workflow"></div>')
    section_title("CARA KERJA", "Eksperimen yang terukur, dari awal sampai akhir.")
    steps=[("Hubungkan atau Unggah","Pilih demo, unggah CSV, atau hubungkan bench lokal."),("Siapkan Data","Periksa satuan, sumber sensor, dan timestamp."),("Perhitungan","Bangun model RPM dan integrasikan daya."),("Evaluasi Hasil","Tinjau error dan batas penggunaan model."),("Buat Laporan","Dokumentasikan hasil dan unduh laporan.")]
    st.html('<div class="workflow">'+''.join(f'<div class="workflow-item"><span>0{i+1} ───</span><h3>{title}</h3><p>{copy}</p></div>' for i,(title,copy) in enumerate(steps))+'</div>')
    section_title("PRATINJAU DASHBOARD", "Seluruh performa. Dalam satu pandangan.", "Preview interaktif berikut menggunakan data Demo / Simulasi, bukan hasil pengukuran hardware.")
    from adapters.simulator import generate_demo
    from components.charts import time_chart
    from components.runtime import with_energy
    demo=with_energy(generate_demo())
    st.warning("DEMO DATA — NOT MEASURED · Ilustrasi fitur dashboard")
    tabs=st.tabs(["Respons RPM", "Daya listrik", "Energi kumulatif"])
    for tab,field,label in zip(tabs,["rpm","power_w","energy_wh"],["RPM","Daya (W)","Energi (Wh)"]):
        with tab: st.plotly_chart(time_chart(demo,field,label), width="stretch", key=f"landing_{field}")
    st.html('<div id="documentation"></div>')
    section_title("METODE YANG DAPAT DIPERIKSA", "Metode yang terbuka. Hasil yang dapat diperiksa.", "Sistem Evaluasi Karakteristik dan Kinerja Motor BLDC Drone Berbasis ESC Menggunakan Metode Numerik.")
    with st.expander("Baca dokumentasi singkat"):
        st.markdown("**Mulai:** buka dashboard, pilih Data Demo atau unggah dataset melalui Data Uji. Kalibrasikan model pada Perhitungan, lalu periksa Evaluasi dan unduh PDF di Laporan.\n\n**Metode:** regresi Least Squares dan integrasi Trapezoidal dihitung manual; NumPy hanya memverifikasi implementasi. Energi input ESC tidak langsung mengukur efisiensi mekanik motor.")
        for name in ["README.md","DEPLOYMENT.md","docs/ACADEMIC_METHODS.md","docs/ARDUPILOT.md"]:
            path=Path(__file__).parent.parent/name
            if path.exists():
                st.download_button(f"Unduh {path.name}",path.read_text(encoding="utf-8"),file_name=path.name,mime="text/markdown")
    if st.button("Buka Dashboard  ↗",type="primary",key="launch_bottom"):
        launch()
    st.html('<footer class="app-footer">PROTOTYPEPERFORMANCE <span>PROYEK METODE NUMERIK · TEKNIK ELEKTRONIKA</span><a href="#documentation">Panduan ↗</a></footer>')
