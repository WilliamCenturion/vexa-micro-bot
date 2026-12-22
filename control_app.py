"""VEXA Micro Bot Streamlit control panel (read-only monitor)."""
from __future__ import annotations
import json, os, threading, time
from collections import deque
from datetime import datetime, timezone
import streamlit as st
from dotenv import load_dotenv
load_dotenv()
try:
    for key, value in st.secrets.items():
        if isinstance(value, (str, int, float, bool)):
            os.environ.setdefault(key, str(value))
except Exception:
    pass
POLL_SECONDS = max(10, int(os.getenv("POLL_SECONDS", "30")))
_lock = threading.Lock()
_stop = threading.Event()
_worker = None
_logs = deque(maxlen=200)
_status = {"running": False, "started_at": None, "last_cycle": None, "last_error": None}
def log(message):
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    with _lock: _logs.appendleft(f"[{stamp}] {message}")
def monitor():
    from config import CONFIG
    from bot.cycle import MicroBotCycle
    from exchange.hyperliquid_info import HyperliquidInfo
    from signals.supabase_source import SupabaseSignalSource
    address = os.getenv("HYPERLIQUID_ACCOUNT_ADDRESS", "").strip()
    if not address: raise RuntimeError("HYPERLIQUID_ACCOUNT_ADDRESS não configurado.")
    cycle = MicroBotCycle(SupabaseSignalSource(), HyperliquidInfo(testnet=CONFIG.testnet), address, CONFIG)
    log("Monitoramento iniciado. Somente leitura; nenhuma ordem será enviada.")
    while not _stop.is_set():
        try:
            result = cycle.run_once()
            decisions = result.get("decisions", [])
            with _lock:
                _status["last_cycle"] = datetime.now(timezone.utc).isoformat()
                _status["last_error"] = None
            log(f"Ciclo concluído: {len(decisions)} decisão(ões).")
            for item in decisions[:20]: log(json.dumps(item, ensure_ascii=False, default=str))
        except Exception as exc:
            with _lock: _status["last_error"] = f"{type(exc).__name__}: {exc}"
            log(f"ERRO: {type(exc).__name__}: {exc}")
        _stop.wait(POLL_SECONDS)
    log("Monitoramento desligado.")
def run_guarded():
    try: monitor()
    except Exception as exc:
        with _lock: _status["last_error"] = f"{type(exc).__name__}: {exc}"
        log(f"Falha ao iniciar: {type(exc).__name__}: {exc}")
    finally:
        with _lock: _status["running"] = False
def start_bot():
    global _worker
    with _lock:
        if _worker is not None and _worker.is_alive(): return False, "O monitoramento já está ligado."
        _stop.clear()
        _status.update(running=True, started_at=datetime.now(timezone.utc).isoformat(), last_cycle=None, last_error=None)
        _worker = threading.Thread(target=run_guarded, name="vexa-monitor", daemon=True)
        _worker.start()
    return True, "Monitoramento ligado."
def stop_bot():
    _stop.set()
    return True, "Desligamento solicitado; o ciclo atual terminará antes de parar."
st.set_page_config(page_title="VEXA Micro Bot | Controle", page_icon="⚡", layout="wide")
password = os.getenv("VEXA_CONTROL_PASSWORD", "")
if not password:
    st.error("Painel bloqueado: configure VEXA_CONTROL_PASSWORD nos Secrets da hospedagem.")
    st.stop()
if not st.session_state.get("authenticated", False):
    st.title("VEXA Micro Bot")
    entered = st.text_input("Senha de acesso", type="password")
    if st.button("Entrar"):
        if entered == password:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Senha incorreta.")
    st.stop()
st.title("VEXA Micro Bot")
st.caption("Painel de controle • Hyperliquid")
with _lock:
    running = bool(_status["running"]); started_at = _status["started_at"]; last_cycle = _status["last_cycle"]; last_error = _status["last_error"]; logs = list(_logs)
c1, c2, c3 = st.columns(3)
c1.metric("Estado", "LIGADO" if running else "DESLIGADO")
c2.metric("Intervalo", f"{POLL_SECONDS}s")
c3.metric("Modo", "SOMENTE LEITURA")
a, b = st.columns(2)
with a:
    if st.button("▶ LIGAR ROBÔ", type="primary", use_container_width=True, disabled=running):
        ok, msg = start_bot(); st.success(msg) if ok else st.warning(msg); st.rerun()
with b:
    if st.button("■ DESLIGAR ROBÔ", use_container_width=True, disabled=not running):
        ok, msg = stop_bot(); st.info(msg); st.rerun()
st.warning("Esta versão monitora sinais e gera decisões. NÃO abre, fecha nem modifica posições na Hyperliquid.")
st.subheader("Estado operacional")
st.write(f\"Iniciado em: {started_at or '—'}\")
st.write(f\"Último ciclo: {last_cycle or '—'}\")
if last_error: st.error(last_error)
st.subheader("Log recente")
st.code("\\n".join(logs) if logs else "Aguardando iniciar o monitoramento...", language="text")
st.caption("O monitoramento roda enquanto o processo Streamlit estiver ativo. Reiniciar ou suspender a hospedagem interrompe o monitoramento.")

