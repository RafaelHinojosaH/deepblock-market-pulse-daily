from typing import List, Dict, Any
from pathlib import Path
import json

from src.core.logger import get_logger

logger = get_logger("narratives-reader")


def load_top_narratives(max_items: int = 3) -> List[Dict[str, Any]]:
    """
    Lee ~/VP/DeepBlockAI/deepblockai-dashboard/data/narratives-ai-detector.json
    y devuelve las top narrativas por score.
    """
    base_path = Path.home() / "VP" / "DeepBlockAI" / "deepblockai-dashboard" / "data"
    file_path = base_path / "narratives-ai-detector.json"

    if not file_path.exists():
        logger.info("No se encontró archivo de narrativas para dashboard.")
        return []

    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.error("Error leyendo narrativas: %s", e)
        return []

    items = payload.get("items", [])
    if not isinstance(items, list):
        return []

    # Ordenar por total_score si existe
    sorted_items = sorted(
        items,
        key=lambda x: x.get("total_score", 0.0),
        reverse=True,
    )

    return sorted_items[:max_items]

