from typing import Dict, Any
import requests

from src.core.logger import get_logger

logger = get_logger("sentiment")

FNG_URL = "https://api.alternative.me/fng/"


def get_fear_greed() -> Dict[str, Any]:
    """
    Devuelve:
    - value (0–100)
    - classification (Extreme Fear, Fear, Neutral, Greed, Extreme Greed)
    - timestamp
    """
    logger.info("Consultando Fear & Greed Index...")
    resp = requests.get(FNG_URL, params={"limit": 1}, timeout=15)
    resp.raise_for_status()
    payload = resp.json()
    data = payload.get("data", [])
    if not data:
        return {"value": None, "classification": None, "raw": payload}

    d = data[0]
    return {
        "value": int(d.get("value", 0)),
        "classification": d.get("value_classification"),
        "timestamp": d.get("timestamp"),
        "raw": d,
    }

