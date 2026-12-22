"""VEXA Micro Bot Streamlit control panel (read-only monitor)."""
from __future__ import annotations
import json, os, threading
from collections import deque
from datetime import datetime, timezone
import streamlit as st
from dotenv import load_dotenv
load_dotenv()
try:
    for key, value in st.secrets.items():
        if isinstance(value, (str, int, float, bool)): os.environ.setdefault(key, str(value))
except Exception: pass
@st.cache_resource
def runtime():
    return {"lock": threading.Lock(), "stop": threading.Event(), "worker": None, "logs": deque(maxlen=200), "status": {"running": False, "started_at": None, "last_cycle": None, "last_error": None}}
R = runtime()
POLL_SECONDS = max(10, int(os.getenv("POLL_SECONDS", "30")))
def log(message):
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    @st.fragment(run_every=2)
def control_view():
    with R["lock"]:
        running = bool(R["status"]["running"])
        started_at = R["status"]["started_at"]
        last_cycle = R["status"]["last_cycle"]
        last_error = R["status"]["last_error"]
        logs = list(R["logs"])
    started_label = started_at if started_at else "—"
    last_label = last_cycle if last_cycle else "—"
    c1, c2, c3 = st.columns(3)
    c1.metric("Estado", "LIGADO" if running else "DESLIGADO")
    c2.metric("Intervalo", f"{POLL_SECONDS}s")
    c3.metric("Modo", "SOMENTE LEITURA")
    a, b = st.columns(2)
    with a:
        if st.button("▶ LIGAR ROBÔ", type="primary", use_container_width=True, disabled=running):
            ok, msg = start_bot()
            st.success(msg) if ok else st.warning(msg)
    with b:
        if st.button("■ DESLIGAR ROBÔ", use_container_width=True, disabled=not running):
            ok, msg = stop_bot()
            st.info(msg)
    st.warning("Esta versão monitora sinais e gera decisões. NÃO abre, fecha nem modifica posições na Hyperliquid.")
    st.subheader("Estado operacional")
    st.write("Iniciado em: " + started_label)
    st.write("Último ciclo: " + last_label)
    if last_error: st.error(last_error)
    st.subheader("Log recente")
    st.code("\\n".join(logs) if logs else "Aguardando iniciar o monitoramento...", language="text")
    st.caption("O monitoramento roda enquanto a aplicação Streamlit estiver ativa. Reiniciar ou suspender a hospedagem interrompe o monitoramento.")
control_view()
