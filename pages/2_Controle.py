"""Interface Streamlit - Aceitação de lotes de concreto (NBR 12655:2022)."""
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from controle import avaliar_lote, exemplar

st.title("🧱 Aceitação de lotes de concreto")
st.caption("NBR 12655:2022, item 6.2.3 · Projeto didático (MCC I, UFMT). "
           "Confira os coeficientes na norma antes de uso profissional.")

proj = st.session_state.get("projeto", {})
if proj:
    st.info("fck e condição vindos da página Dosagem.")
col1, col2 = st.columns(2)
fck = col1.number_input("fck de projeto (MPa)", 10.0, 100.0, float(proj.get("fck", 30.0)), 1.0)
condicao = col2.selectbox("Condição de preparo", ["A", "B", "C"],
                          index=["A", "B", "C"].index(proj.get("condicao", "A")))
tipo_rot = st.radio("Tipo de controle",
                    ["Amostragem parcial", "Amostragem total (100 %)",
                     "Caso excepcional (≤ 10 m³)"], horizontal=True)
tipo = {"Amostragem parcial": "parcial",
        "Amostragem total (100 %)": "total",
        "Caso excepcional (≤ 10 m³)": "excepcional"}[tipo_rot]
volume = st.number_input("Volume do lote (m³)", 0.0, 500.0, 40.0, 1.0)

st.subheader("Resultados dos corpos de prova (MPa)")
st.write("Cada linha é uma betonada (2 CPs). O exemplar vale o maior dos dois.")
base = pd.DataFrame({"CP1": [33.0, 35.0, 34.0, 36.0, 32.0, 37.0],
                     "CP2": [34.0, 34.5, 35.5, 35.0, 33.0, 36.0]})
df = st.data_editor(base, num_rows="dynamic", width="stretch")
df = df.dropna()

if st.button("Avaliar lote", type="primary"):
    if df.empty:
        st.error("Informe ao menos uma betonada.")
        st.stop()
    exemplares = [exemplar(a, b) for a, b in zip(df["CP1"], df["CP2"])]
    try:
        r = avaliar_lote(exemplares, fck, condicao, tipo, volume)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    for a in r.avisos:
        st.warning(a)
    (st.success if r.aprovado else st.error)(r.mensagem)
    c1, c2, c3 = st.columns(3)
    c1.metric("Exemplares (n)", len(exemplares))
    c2.metric("fck,est (MPa)", f"{r.fck_est:.1f}")
    c3.metric("fck projeto (MPa)", f"{fck:.1f}")
    st.write(f"**Método:** {r.metodo}")
    with st.expander("Detalhes do cálculo"):
        st.json({k: round(v, 3) if isinstance(v, float) else v
                 for k, v in r.detalhes.items()})

    fig, ax = plt.subplots()
    ax.bar(range(1, len(exemplares) + 1), exemplares, color="#b5651d")
    ax.axhline(fck, color="k", ls="--", label=f"fck = {fck:g}")
    ax.axhline(r.fck_est, color="r", ls=":", label=f"fck,est = {r.fck_est:.1f}")
    ax.set_xlabel("Exemplar (betonada)")
    ax.set_ylabel("Resistência (MPa)")
    ax.legend()
    st.pyplot(fig)

    out = pd.DataFrame({"betonada": range(1, len(exemplares) + 1),
                        "exemplar_MPa": exemplares})
    out["fck_projeto"], out["fck_est"] = fck, round(r.fck_est, 2)
    out["resultado"] = "ACEITO" if r.aprovado else "NÃO CONFORME"
    st.download_button("Baixar CSV", out.to_csv(index=False).encode("utf-8"),
                       "lote.csv", "text/csv")
