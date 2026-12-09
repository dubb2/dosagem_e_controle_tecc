"""Página inicial."""
import streamlit as st

st.title("🧱 Concreto: dosagem e controle")
st.caption("Projeto didático · MCC I · UFMT")

st.markdown("""
Dois módulos que fecham o ciclo do concreto estrutural:

1. **Dosagem (IPT/EPUSP):** a partir de três traços de laboratório, ajusta as leis
   de Abrams, Lyse e Molinari e calcula o traço para o fck de projeto.
2. **Controle (NBR 12655:2022):** calcula o fck,est dos lotes e decide aceitar
   ou abrir não conformidade.

Use o menu lateral. O fck e a condição de preparo definidos na dosagem são
repassados ao controle.
""")
proj = st.session_state.get("projeto")
if proj:
    st.info(f"Projeto atual: fck = {proj['fck']:g} MPa · condição {proj['condicao']}")
st.page_link("pages/1_Dosagem.py", label="Ir para Dosagem", icon="🧪")
st.page_link("pages/2_Controle.py", label="Ir para Controle", icon="✅")
st.warning("Ferramenta educacional: confira normas e valores antes de uso profissional.")
