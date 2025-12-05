from typing import Dict, Any, List
from datetime import datetime


def _fmt_usd(v: float) -> str:
    if v >= 1_000_000_000_000:
        return f"{v/1_000_000_000_000:.2f}T"
    if v >= 1_000_000_000:
        return f"{v/1_000_000_000:.2f}B"
    if v >= 1_000_000:
        return f"{v/1_000_000:.2f}M"
    if v >= 1_000:
        return f"{v/1_000:.2f}K"
    return f"{v:.0f}"


def _fmt_pct(v: float) -> str:
    sign = "🟢" if v > 0 else "🔴" if v < 0 else "⚪️"
    return f"{sign} {v:+.2f}%"


def build_market_pulse_message(
    global_market: Dict[str, Any],
    btc_eth: Dict[str, Any],
    movers: Dict[str, List[Dict[str, Any]]],
    fear_greed: Dict[str, Any],
    chains: List[Dict[str, Any]],
    narratives: List[Dict[str, Any]],
    vs: str = "USD",
) -> str:
    vs = vs.upper()
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    lines: List[str] = []

    # Header
    lines.append("📊 *DeepBlockAI — Market Pulse Daily*")
    lines.append(f"_Resumen diario automático — {now_str}_")
    lines.append("")

    # 1) Resumen del mercado
    mc = global_market.get("total_market_cap", 0.0)
    vol = global_market.get("total_volume_24h", 0.0)
    btc_dom = global_market.get("btc_dominance", 0.0)

    lines.append("🌐 *Resumen de mercado*")
    lines.append(
        f"• Market Cap total: `${_fmt_usd(mc)} {vs}`\n"
        f"• Volumen 24h: `${_fmt_usd(vol)} {vs}`\n"
        f"• Dominancia BTC: `{btc_dom:.2f}%`"
    )
    lines.append("")

    # 2) BTC / ETH niveles
    btc = btc_eth.get("btc", {})
    eth = btc_eth.get("eth", {})

    lines.append("🪙 *BTC & ETH*")
    lines.append(
        f"*BTC* — `${btc.get('price', 0):,.0f} {vs}`  "
        f"({ _fmt_pct(btc.get('percent_change_24h', 0.0)) })\n"
        f"MC: `${_fmt_usd(btc.get('market_cap', 0.0))} {vs}` · "
        f"Vol 24h: `${_fmt_usd(btc.get('volume_24h', 0.0))} {vs}`"
    )
    lines.append(
        f"*ETH* — `${eth.get('price', 0):,.0f} {vs}`  "
        f"({ _fmt_pct(eth.get('percent_change_24h', 0.0)) })\n"
        f"MC: `${_fmt_usd(eth.get('market_cap', 0.0))} {vs}` · "
        f"Vol 24h: `${_fmt_usd(eth.get('volume_24h', 0.0))} {vs}`"
    )
    lines.append("")

    # 3) Gainers / Losers
    lines.append("📈 *Top Gainers 24h*")
    for c in movers.get("gainers", []):
        lines.append(
            f"• `{c['symbol']}` — `{_fmt_pct(c['percent_change_24h'])}` · "
            f"Precio: `${c['price']:.4f} {vs}` · MC: `${_fmt_usd(c['market_cap'])} {vs}`"
        )
    if not movers.get("gainers"):
        lines.append("• Sin datos.")

    lines.append("")
    lines.append("📉 *Top Losers 24h*")
    for c in movers.get("losers", []):
        lines.append(
            f"• `{c['symbol']}` — `{_fmt_pct(c['percent_change_24h'])}` · "
            f"Precio: `${c['price']:.4f} {vs}` · MC: `${_fmt_usd(c['market_cap'])} {vs}`"
        )
    if not movers.get("losers"):
        lines.append("• Sin datos.")
    lines.append("")

    # 4) Sentimiento
    fg_val = fear_greed.get("value")
    fg_class = fear_greed.get("classification") or "N/A"
    emoji = "😱" if fg_val is not None and fg_val <= 25 else \
            "😬" if fg_val is not None and fg_val <= 45 else \
            "😐" if fg_val is not None and fg_val <= 55 else \
            "😏" if fg_val is not None and fg_val <= 75 else "🤤"

    lines.append("🧠 *Sentimiento — Fear & Greed*")
    if fg_val is not None:
        lines.append(f"• Índice actual: *{fg_val}/100* — *{fg_class}* {emoji}")
        lines.append(
            "_Fuente: Fear & Greed Index de alternative.me_"
        )
    else:
        lines.append("• Sin datos de sentimiento disponibles.")
    lines.append("")

    # 5) Cadenas líderes
    lines.append("⛓️ *Cadenas líderes por TVL*")
    for ch in chains:
        lines.append(
            f"• *{ch['name']}* — TVL: `${_fmt_usd(ch['tvl'])} {vs}`"
        )
    if not chains:
        lines.append("• Sin datos de cadenas.")
    lines.append("")

    # 6) Narrativas del día (si hay)
    if narratives:
        lines.append("🧩 *Narrativas del día* (desde narratives-ai-detector)")
        for n in narratives:
            label = n.get("label", "Narrativa")
            score = n.get("total_score", 0.0)
            src = n.get("sources_contributed", {})
            src_str = ", ".join(f"{k}:{v}" for k, v in src.items()) if src else "—"
            lines.append(
                f"• *{label}* — Score: `{score:.1f}` · Fuentes: {src_str}"
            )
        lines.append("")

    lines.append("—")
    lines.append("DeepBlockAI — *market-pulse-daily*")

    return "\n".join(lines)

