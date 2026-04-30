"""
东方财富 - A股实时行情查询工具

使用东方财富公开推送接口，无需API key。
"""

import asyncio
import json
import logging
import urllib.parse
import urllib.request
from typing import Any

logger = logging.getLogger("stock_skill.quote")

API_URL = "https://push2.eastmoney.com/api/qt/ulist/get"


def _fetch_quote(secids: str) -> dict[str, Any]:
    """同步请求东方财富行情接口。"""
    params = {
        "fltt": "1",
        "invt": "2",
        "fields": "f14,f12,f13,f1,f2,f4,f3,f152,f124",
        "secids": secids,
        "ut": "fa5fd1943c7b386f172d6893dbfba10b",
        "pn": "1",
        "np": "1",
        "pz": "20",
        "dect": "1",
        "wbp2u": "|0|0|0|web",
    }
    url = f"{API_URL}?{urllib.parse.urlencode(params)}"
    logger.info("stock_quote_em request: secids='%s'", secids)

    req = urllib.request.Request(
        url,
        headers={
            "Accept": "*/*",
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://quote.eastmoney.com/",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        obj = json.loads(raw)
        diff = (((obj or {}).get("data") or {}).get("diff") or [])
        if not diff:
            return {"error": "no data"}
        d = diff[0]
        price = (d.get("f2") or 0) / 100.0
        change = (d.get("f4") or 0) / 100.0
        pct = (d.get("f3") or 0) / 100.0
        return {
            "name": d.get("f14"),
            "code": d.get("f12"),
            "exchange": d.get("f13"),
            "price": round(price, 4),
            "change": round(change, 4),
            "pct": round(pct, 4),
            "raw": d,
        }


async def stock_quote_em(secids: str) -> dict[str, Any]:
    """
    查询A股实时行情。

    Args:
        secids: 交易所代码.股票代码，例如 '0.300059'(深圳) 或 '1.600000'(上海)

    Returns:
        包含 name, code, exchange, price, change, pct 等字段的字典。
        出错时返回 {"error": "..."}。
    """
    if not secids or not secids.strip():
        return {"error": "secids is required, e.g. '0.300059' (SZ) or '1.600000' (SH)"}
    try:
        return await asyncio.to_thread(_fetch_quote, secids.strip())
    except Exception as e:
        logger.error("stock_quote_em error: %s", e)
        return {"error": str(e)}
