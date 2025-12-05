from typing import Dict, Any, List
import requests

from src.core.logger import get_logger
from config.settings import Settings


logger = get_logger("market-data")

BASE_URL = "https://api.alternative.me/v2"


def _get_json(endpoint: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """
    Helper para hacer GET a la API de alternative.me y devolver JSON.
    """
    url = f"{BASE_URL}/{endpoint.lstrip('/')}"
    resp = requests.get(url, params=params or {}, timeout=25)
    resp.raise_for_status()
    return resp.json()


def _safe_float(value, default: float = 0.0) -> float:
    """
    Convierte a float de forma segura:
    - None -> default
    - valores no numéricos -> default
    """
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def get_global_market(settings: Settings) -> Dict[str, Any]:
    """
    Devuelve:
    - total_market_cap
    - total_volume_24h
    - btc_dominance
    usando /v2/global/
    """
    logger.info("Consultando datos globales de mercado...")
    vs = settings.market_vs_currency.upper()
    data = _get_json("global/", params={"convert": vs})

    d = data.get("data", {})
    quotes = d.get("quotes", {})
    quote = quotes.get(vs, {})

    return {
        "total_market_cap": _safe_float(quote.get("total_market_cap"), 0.0),
        "total_volume_24h": _safe_float(quote.get("total_volume_24h"), 0.0),
        "btc_dominance": _safe_float(
            d.get("bitcoin_percentage_of_market_cap"), 0.0
        ),
    }


def _ticker(
    limit: int = 100,
    sort: str = "rank",
    convert: str = "USD",
) -> List[Dict[str, Any]]:
    """
    Wrapper de /v2/ticker/ que devuelve una lista de monedas.
    """
    data = _get_json(
        "ticker/",
        params={
            "limit": limit,
            "convert": convert.upper(),
            "sort": sort,
            "structure": "array",
        },
    )
    return data.get("data", [])


def get_btc_eth(settings: Settings) -> Dict[str, Any]:
    """
    Devuelve info clave de BTC y ETH:
    - price
    - volume_24h
    - percent_change_24h
    - percent_change_7d
    - market_cap
    """
    logger.info("Consultando BTC y ETH...")
    vs = settings.market_vs_currency.upper()

    btc = _get_json("ticker/bitcoin/", params={"convert": vs})
    eth = _get_json("ticker/ethereum/", params={"convert": vs})

    def parse_coin(payload: Dict[str, Any]) -> Dict[str, Any]:
        data_dict = payload.get("data", {})
        # /v2/ticker/bitcoin devuelve un dict con un solo key numérico
        if isinstance(data_dict, dict):
            # tomar el primer elemento
            _, data = next(iter(data_dict.items()), (None, {}))
        else:
            data = {}

        quotes = data.get("quotes", {})
        q = quotes.get(vs, {})

        return {
            "name": data.get("name"),
            "symbol": data.get("symbol"),
            "price": _safe_float(q.get("price"), 0.0),
            "volume_24h": _safe_float(q.get("volume_24h"), 0.0),
            "percent_change_24h": _safe_float(
                q.get("percent_change_24h"), 0.0
            ),
            "percent_change_7d": _safe_float(
                q.get("percent_change_7d"), 0.0
            ),
            "market_cap": _safe_float(q.get("market_cap"), 0.0),
        }

    return {
        "btc": parse_coin(btc),
        "eth": parse_coin(eth),
    }


def get_gainers_losers(settings: Settings) -> Dict[str, List[Dict[str, Any]]]:
    """
    Usa /v2/ticker/ con sort=percent_change_24h para sacar winners y losers.
    Devuelve:
      {
        "gainers": [ ... ],
        "losers": [ ... ],
      }
    """
    logger.info("Consultando gainers/losers...")
    vs = settings.market_vs_currency.upper()
    coins = _ticker(limit=200, sort="percent_change_24h", convert=vs)

    if not isinstance(coins, list):
        logger.warning("Respuesta inesperada de /ticker/; usando listas vacías.")
        return {"gainers": [], "losers": []}

    # Ordenados de menor a mayor % 24h
    coins_sorted = sorted(
        coins,
        key=lambda c: (
            c.get("quotes", {})
            .get(vs, {})
            .get("percent_change_24h", 0.0)
            or 0.0
        ),
    )

    losers = coins_sorted[: settings.top_losers]
    gainers = list(reversed(coins_sorted[-settings.top_gainers:]))

    def map_coin(c: Dict[str, Any]) -> Dict[str, Any]:
        q = c.get("quotes", {}).get(vs, {})
        return {
            "name": c.get("name"),
            "symbol": c.get("symbol"),
            "price": _safe_float(q.get("price"), 0.0),
            "market_cap": _safe_float(q.get("market_cap"), 0.0),
            "percent_change_24h": _safe_float(
                q.get("percent_change_24h"), 0.0
            ),
            "percent_change_7d": _safe_float(
                q.get("percent_change_7d"), 0.0
            ),
        }

    return {
        "gainers": [map_coin(c) for c in gainers],
        "losers": [map_coin(c) for c in losers],
    }

