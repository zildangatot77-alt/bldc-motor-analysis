import streamlit as st
from components.runtime import empty_guard,current_model,metrics_for,integrate_dataset
from core.interpretation import engineering_interpretation


def render(frame):
    if empty_guard(frame): return
    model=current_model(frame)
    metrics,validation=metrics_for(frame,True)
    result=integrate_dataset(frame)
    st.caption("Pembahasan berbasis aturan dari parameter yang dihitung. Bukan keluaran AI generatif dan bukan sertifikasi kelayakan motor.")
    notes=engineering_interpretation(frame,model=model,metrics=metrics,integration=result)
    for i,note in enumerate(notes):
        with st.container(border=True):
            st.markdown(f"**{i+1:02d} / Temuan teknik**")
            st.write(note)
    if model and metrics is None: st.warning("Model belum dievaluasi pada sesi terpisah di filter ini. Kesimpulan kemampuan prediksi masih terbatas.")
    st.subheader("Batas interpretasi pengujian")
    st.markdown("Tanpa propeller, beban aerodinamika tidak mewakili penerbangan. Jangan menggunakan hasil tanpa beban untuk menyimpulkan thrust, kemampuan angkat, atau efisiensi terbang.\n\nEnergi listrik input ESC mengukur konsumsi listrik pada titik sensor. **Efisiensi mekanik memerlukan data torsi dan kecepatan putar** untuk menghitung daya mekanik, serta kejelasan batas sistem pengukuran.")
    st.download_button("Unduh interpretasi (TXT)","\n\n".join(notes),"engineering_interpretation.txt","text/plain")
