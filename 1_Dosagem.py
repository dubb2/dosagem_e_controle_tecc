"""Dosagem IPT/EPUSP."""
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from dosagem import (TracoLab, ajustar_leis, dosar, DENS_PADRAO, CAA)

st.title("🧪 Dosagem IPT/EPUSP")
st.caption("Método experimental: o programa processa os ensaios, não os substitui.")

c1, c2, c3 = st.columns(3)
fck = c1.number_input("fck de projeto (MPa)", 10.0, 100.0, 30.0, 1.0)
condicao = c2.selectbox("Condição de preparo", ["A", "B", "C"])
caa_rot = c3.selectbox("Classe de agressividade", ["Não verificar", "I", "II", "III", "IV"])
caa = None if caa_rot == "Não verificar" else caa_rot
alpha = st.slider("Teor de argamassa seca (α)", 0.40, 0.65, 0.50, 0.01)

with st.expander("Massas específicas (kg/m³)"):
    d = {k: st.number_input(k, 500.0, 5000.0, v, 10.0) for k, v in DENS_PADRAO.items()}

st.subheader("Traços de laboratório")
st.caption("⚠️ Valores iniciais HIPOTÉTICOS, apenas para demonstração. Substitua pelos seus ensaios.")
base = pd.DataFrame({"m (agreg./cimento)": [3.5, 5.0, 6.5],
                     "a/c": [0.38, 0.50, 0.63],
                     "fc28 (MPa)": [43.5, 33.0, 24.5],
                     "ρ fresco (kg/m³, opcional)": [None, None, None]})
df = st.data_editor(base, num_rows="dynamic", width="stretch")

if st.button("Calcular traço", type="primary"):
    try:
        df2 = df.dropna(subset=["m (agreg./cimento)", "a/c", "fc28 (MPa)"])
        tracos = [TracoLab(r.iloc[0], r.iloc[1], r.iloc[2],
                           None if pd.isna(r.iloc[3]) else r.iloc[3])
                  for _, r in df2.iterrows()]
        L = ajustar_leis(tracos, alpha, d)
        res = dosar(L, fck, condicao, alpha, caa, d)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    st.session_state["projeto"] = {"fck": fck, "condicao": condicao}
    for a in res.avisos:
        st.warning(a)
    st.success(f"Traço em massa: **{res.traco_texto}**  (cimento : areia : brita : a/c)")
    k1, k2, k3 = st.columns(3)
    k1.metric("fcj (MPa)", f"{res.fcj:.1f}", help=f"fck + 1,65 · {res.sd:g}")
    k2.metric("a/c adotado", f"{res.ac:.2f}")
    k3.metric("fc previsto (MPa)", f"{res.fc_previsto:.1f}")
    st.subheader("Consumo por m³ de concreto")
    st.table(pd.DataFrame({"Material": ["Cimento", "Areia", "Brita", "Água"],
                           "kg/m³": [round(res.cimento, 1), round(res.areia, 1),
                                     round(res.brita, 1), round(res.agua, 1)]}))
    with st.expander("Leis ajustadas"):
        st.markdown(
            f"- **Abrams:** fc = {L.k1:.1f} / {L.k2:.2f}^(a/c)  (R² = {L.r2_abrams:.3f})\n"
            f"- **Lyse:** m = {L.k3:.2f} + {L.k4:.2f}·(a/c)  (R² = {L.r2_lyse:.3f})\n"
            f"- **Molinari:** C = 1000 / ({L.k5:.4f} + {L.k6:.4f}·m)  (R² = {L.r2_molinari:.3f})")

    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    lo, hi = min(L.ac_min, res.ac) * 0.9, max(L.ac_max, res.ac) * 1.1
    x = np.linspace(lo, hi, 60)
    ax[0].plot(x, L.fc(x), "k-"); ax[0].set_title("Abrams")
    ax[0].scatter([t.ac for t in tracos], [t.fc28 for t in tracos], color="#b5651d")
    ax[0].scatter([res.ac], [res.fc_previsto], marker="*", s=180, color="r")
    ax[0].set(xlabel="a/c", ylabel="fc28 (MPa)")
    ax[1].plot(x, L.m(x), "k-"); ax[1].set_title("Lyse")
    ax[1].scatter([t.ac for t in tracos], [t.m for t in tracos], color="#b5651d")
    ax[1].scatter([res.ac], [res.m], marker="*", s=180, color="r")
    ax[1].set(xlabel="a/c", ylabel="m")
    mm = np.linspace(L.m_min * 0.9, L.m_max * 1.1, 60)
    ax[2].plot(mm, L.consumo(mm), "k-"); ax[2].set_title("Molinari")
    ax[2].scatter([res.m], [res.cimento], marker="*", s=180, color="r")
    ax[2].set(xlabel="m", ylabel="C (kg/m³)")
    fig.tight_layout()
    st.pyplot(fig)
    st.info("Projeto salvo: a página **Controle** já usará este fck e esta condição.")
