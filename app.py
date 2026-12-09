"""Roteador do app: declara as páginas explicitamente."""
import os
import streamlit as st

st.set_page_config(page_title="Concreto: dosagem e controle", page_icon="🧱")

AQUI = os.path.dirname(os.path.abspath(__file__))
PAGINAS = [("inicio.py", "Início", "🏠", True),
           ("pages/1_Dosagem.py", "Dosagem", "🧪", False),
           ("pages/2_Controle.py", "Controle", "✅", False)]

faltando = [p for p, *_ in PAGINAS if not os.path.exists(os.path.join(AQUI, p))]
if faltando:
    st.error("Arquivos não encontrados no repositório: " + ", ".join(f"`{f}`" for f in faltando))
    st.write("Arquivos na pasta do app:", sorted(os.listdir(AQUI)))
    st.stop()

pg = st.navigation([st.Page(p, title=t, icon=i, default=d) for p, t, i, d in PAGINAS])
pg.run()
