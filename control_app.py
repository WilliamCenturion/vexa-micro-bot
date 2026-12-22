"""VEXA Micro Bot read-only control panel."""
from __future__ import annotations
import json
import os
import threading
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

@st.cache_resource
def get_runtime():
    return {
        "lock": threading.Lock(),
        "stop": threading.Event(),
        "worker": None,
        "logs": deque(maxlen=200),
        "status": {"running": False, "started_at": None, "last_cycle": None, "last_error": None},
        "diagnostics": [],
    }

R = get_runtime()
POLL_SECONDS = max(10, int(os.getenv("POLL_SECONDS", "30")))

def log(message):
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    with R["lock"]:
        R["logs"].appendleft(f"[{stamp}] {message}")

def monitor():
    from config import CONFIG
    from bot.cycle import MicroBotCycle
    from exchange.hyperliquid_info import HyperliquidInfo
    from signals.supabase_source import SupabaseSignalSource
    address = os.getenv("HYPERLIQUID_ACCOUNT_ADDRESS", "").strip()
    if not address:
        raise RuntimeError("HYPERLIQUID_ACCOUNT_ADDRESS não configurado nos Secrets.")
    cycle = MicroBotCycle(SupabaseSignalSource(), HyperliquidInfo(testnet=CONFIG.testnet), address, CONFIG)
    log("Monitoramento iniciado. Somente leitura; nenhuma ordem será enviada.")
    while not R["stop"].is_set():
        try:
            result = cycle.run_once()
            decisions = result.get("decisions", [])
            with R["lock"]:
                R["status"]["last_cycle"] = datetime.now(timezone.utc).isoformat()
                R["status"]["last_error"] = None
            log(f"Ciclo concluído: {len(decisions)} decisão(ões).")
            for item in decisions[:20]:
                log(json.dumps(item, ensure_ascii=False, default=str))
        except Exception as exc:
            with R["lock"]:
                R["status"]["last_error"] = f"{type(exc).__name__}: {exc}"
            log(f"ERRO no ciclo: {type(exc).__name__}: {exc}")
        R["stop"].wait(POLL_SECONDS)
    log("Monitoramento desligado.")

def worker_main():
    try:
        monitor()
    except Exception as exc:
        with R["lock"]:
            R["status"]["last_error"] = f"{type(exc).__name__}: {exc}"
        log(f"Falha ao iniciar: {type(exc).__name__}: {exc}")
    finally:
        with R["lock"]:
            R["status"]["running"] = False

def start_bot():
    with R["lock"]:
        worker = R["worker"]
        if worker is not None and worker.is_alive():
            return False, "O monitoramento já está ligado."
        R["stop"].clear()
        R["status"].update(running=True, started_at=datetime.now(timezone.utc).isoformat(), last_cycle=None, last_error=None)
        R["worker"] = threading.Thread(target=worker_main, name="vexa-monitor", daemon=True)
        R["worker"].start()
    return True, "Monitoramento ligado."

def stop_bot():
    R["stop"].set()
    return True, "Desligamento solicitado; o ciclo atual terminará antes de parar."

def diagnose_hyperliquid():
    import requests
    from config import CONFIG
    address = os.getenv("HYPERLIQUID_ACCOUNT_ADDRESS", "").strip()
    if not address:
        return ["FALHOU: endereço público da conta não configurado."]
    endpoint = "https://api.hyperliquid-testnet.xyz/info" if CONFIG.testnet else "https://api.hyperliquid.xyz/info"
    results = [f"Ambiente: {'TESTNET' if CONFIG.testnet else 'MAINNET'}"]
    checks = [
        ("Estado da conta", {"type": "clearinghouseState", "user": address}),
        ("Ordens abertas", {"type": "openOrders", "user": address}),
    ]
    for label, payload in checks:
        try:
            response = requests.post(endpoint, json=payload, timeout=10)
            if not response.ok:
                detail = response.text[:250].replace("\\n", " ")
                results.append(f"{label}: HTTP {response.status_code} — {detail}")
            else:
                data = response.json()
                count = len(data.get("assetPositions", [])) if label == "Estado da conta" else len(data)
                results.append(f"{label}: OK — {count} registro(s).")
        except Exception as exc:
            results.append(f"{label}: {type(exc).__name__} — {exc}")
    return results

st.set_page_config(page_title="VEXA Micro Bot | Controle", page_icon="⚡", layout="wide")
st.title("VEXA Micro Bot")
st.caption("Painel de controle • Hyperliquid")

@st.fragment(run_every=2)
def control_view():
    with R["lock"]:
        running = bool(R["status"]["running"])
        started_at = R["status"]["started_at"]
        last_cycle = R["status"]["last_cycle"]
        last_error = R["status"]["last_error"]
        logs = list(R["logs"])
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
    if st.button("TESTAR CONEXÃO HYPERLIQUID", use_container_width=True):
        with st.spinner("Testando as consultas de leitura..."):
            checks = diagnose_hyperliquid()
        with R["lock"]:
            R["diagnostics"] = checks
    with R["lock"]:
        diagnostic_results = list(R["diagnostics"])
    if diagnostic_results:
        st.subheader("Resultado do teste de conexão")
        for check in diagnostic_results:
            st.write(check)
    st.subheader("Estado operacional")
    st.write("Iniciado em: " + (started_at or "—"))
    st.write("Último ciclo: " + (last_cycle or "—"))
    if last_error:
        st.error(last_error)
    st.subheader("Log recente")
    st.code("\\n".join(logs) if logs else "Aguardando iniciar o monitoramento...", language="text")
    st.caption("O monitoramento roda enquanto a aplicação Streamlit estiver ativa. Reiniciar ou suspender a hospedagem interrompe o monitoramento.")

control_view()
