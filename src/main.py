from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime, timezone
import json
import sys

from config.settings import get_settings
from src.core.logger import get_logger
from src.core.telegram_client import send_telegram_message
from src.core.formatting import build_market_pulse_message
from src.sources.market_data import (
    get_global_market,
    get_btc_eth,
    get_gainers_losers,
)
from src.sources.sentiment import get_fear_greed
from src.sources.chains_volume import get_top_chains
from src.sources.narratives_reader import load_top_narratives

logger = get_logger("market-pulse-daily")

# 📁 Rutas base del proyecto
ROOT_DIR = Path(__file__).resolve().parents[1]
STORAGE_DIR = ROOT_DIR / "storage"
PROCESSED_DIR = STORAGE_DIR / "processed"

# 📊 Carpeta de datos del dashboard
DASHBOARD_DATA_DIR = ROOT_DIR.parent / "deepblockai-dashboard" / "data"

# 🔗 Integración opcional con dashboard (writer.py)
DASHBOARD_PATH = ROOT_DIR.parent / "deepblockai-dashboard"
if DASHBOARD_PATH.exists():
    sys.path.append(str(DASHBOARD_PATH))
    try:
        from writer import save_bot_payload  # type: ignore
    except Exception:
        save_bot_payload = None
else:
    save_bot_payload = None


def _build_dashboard_items(
    global_market: Dict[str, Any],
    btc_eth: Dict[str, Any],
    movers: Dict[str, List[Dict[str, Any]]],
    fear_greed: Dict[str, Any],
    chains: List[Dict[str, Any]],
    narratives: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = [
        {
            "type": "global",
            "total_market_cap": global_market.get("total_market_cap", 0.0),
            "total_volume_24h": global_market.get("total_volume_24h", 0.0),
            "btc_dominance": global_market.get("btc_dominance", 0.0),
        },
        {
            "type": "btc",
            **btc_eth.get("btc", {}),
        },
        {
            "type": "eth",
            **btc_eth.get("eth", {}),
        },
        {
            "type": "fear_greed",
            "value": fear_greed.get("value"),
            "classification": fear_greed.get("classification"),
        },
        {
            "type": "chains",
            "chains": chains,
        },
        {
            "type": "gainers",
            "coins": movers.get("gainers", []),
        },
        {
            "type": "losers",
            "coins": movers.get("losers", []),
        },
    ]

    if narratives:
        items.append(
            {
                "type": "narratives",
                "items": narratives,
            }
        )

    return items


def _save_json_for_dashboard(items: List[Dict[str, Any]]) -> None:
    """
    Guarda el resultado en:
      - storage/processed/market-pulse_YYYYMMDD_HHMMSS.json     (histórico interno)
      - ../deepblockai-dashboard/data/market-pulse-latest.json  (consumido por el dashboard)
    """
    try:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        DASHBOARD_DATA_DIR.mkdir(parents=True, exist_ok=True)

        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

        internal_path = PROCESSED_DIR / f"market-pulse_{ts}.json"
        dashboard_path = DASHBOARD_DATA_DIR / "market-pulse-latest.json"

        # Guardar histórico interno
        with internal_path.open("w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

        # Actualizar archivo del dashboard
        dashboard_path.write_text(internal_path.read_text(encoding="utf-8"), encoding="utf-8")

        logger.info(f"💾 JSON guardado en {internal_path}")
        logger.info(f"📊 JSON actualizado para dashboard en {dashboard_path}")
    except Exception as e:
        logger.error(f"❌ Error guardando JSON para dashboard: {e}")


def run():
    settings = get_settings()
    logger.info("🚀 Iniciando market-pulse-daily (env=%s)", settings.env)

    # 1) Global market
    global_market = get_global_market(settings)

    # 2) BTC / ETH
    btc_eth = get_btc_eth(settings)

    # 3) Top gainers / losers
    movers = get_gainers_losers(settings)

    # 4) Fear & Greed
    fear_greed = get_fear_greed()

    # 5) Top chains por TVL
    chains = get_top_chains(settings)

    # 6) Narrativas desde el dashboard (si están habilitadas)
    narratives: List[Dict[str, Any]] = []
    if settings.include_narratives:
        narratives = load_top_narratives()

    # 7) Items para dashboard
    dashboard_items = _build_dashboard_items(
        global_market=global_market,
        btc_eth=btc_eth,
        movers=movers,
        fear_greed=fear_greed,
        chains=chains,
        narratives=narratives,
    )

    # 8) Guardar JSON para dashboard + histórico
    _save_json_for_dashboard(dashboard_items)

    # 9) Integración opcional con writer.save_bot_payload
    if save_bot_payload:
        try:
            save_bot_payload("market-pulse-daily", dashboard_items)
            logger.info("🧩 Payload enviado a writer.save_bot_payload")
        except Exception as e:
            logger.error("❌ Error llamando a save_bot_payload: %s", e)

    # 10) Construir mensaje para Telegram
    text = build_market_pulse_message(
        global_market=global_market,
        btc_eth=btc_eth,
        movers=movers,
        fear_greed=fear_greed,
        chains=chains,
        narratives=narratives,
        vs=settings.market_vs_currency,
    )

    # 11) Enviar a Telegram
    send_telegram_message(
        settings.telegram_bot_token,
        settings.telegram_chat_id,
        text,
        disable_web_page_preview=False,
    )


if __name__ == "__main__":
    run()

