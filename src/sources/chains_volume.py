from typing import List, Dict, Any
import requests

from src.core.logger import get_logger
from config.settings import Settings

logger = get_logger("chains-volume")

CHAINS_URL = "https://api.llama.fi/chains"


def get_top_chains(settings: Settings) -> List[Dict[str, Any]]:
    """
    Devuelve las top N cadenas por TVL.
    """
    logger.info("Consultando cadenas en DeFiLlama...")
    resp = requests.get(CHAINS_URL, timeout=25)
    resp.raise_for_status()
    data = resp.json()

    # data es una lista de dicts; buscamos campos típicos.
    chains = []
    for c in data:
        name = c.get("name") or c.get("chain") or c.get("gecko_id")
        if not name:
            continue
        tvl = float(c.get("tvl", 0.0) or c.get("tvlUsd", 0.0))
        if tvl <= 0:
            continue

        chains.append(
            {
                "name": name,
                "tvl": tvl,
                "tokenSymbol": c.get("tokenSymbol"),
            }
        )

    chains_sorted = sorted(chains, key=lambda x: x["tvl"], reverse=True)
    return chains_sorted[: settings.top_chains]

