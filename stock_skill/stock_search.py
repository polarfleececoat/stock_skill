"""
东方财富 - A股股票搜索工具

使用东方财富公开搜索接口，无需API key。
"""

import asyncio
import json
import logging
import urllib.parse
import urllib.request
from typing import Any

logger = logging.getLogger("stock_skill.search")

SEARCH_URL = "https://search-codetable.eastmoney.com/codetable/search/web"


def _fetch_search(query: str) -> dict[str, Any]:
    """同步请求东方财富搜索接口。"""
    params = {
        "client": "web",
        "clientType": "webSuggest",
        "clientVersion": "lastest",
        "keyword": query,
        "pageIndex": "1",
        "pageSize": "10",
        "securityFilter": "",
    }
    url = f"{SEARCH_URL}?{urllib.parse.urlencode(params)}"
    logger.info("stock_search_em request: query='%s'", query)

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
        obj = json.loads(raw) if raw else {}
        data = (obj or {}).get("result") or []
        items = []
        for d in data:
            code = (str(d.get("code") or "")).strip()
            name = (d.get("shortName") or "").strip()
            market = d.get("market")
            if code and name and len(code) == 6 and code.isdigit():
                items.append({"code": code, "name": name, "market": market})
        return {"items": items}


async def stock_search_em(query: str) -> dict[str, Any]:
    """
    搜索A股股票。

    Args:
        query: 搜索关键词（股票名称或代码）

    Returns:
        {"items": [{"code": "600519", "name": "贵州茅台", "market": ...}, ...]}
        出错时返回 {"error": "...", "items": []}。
    """
    if not query or not query.strip():
        return {"error": "query is required", "items": []}
    try:
        return await asyncio.to_thread(_fetch_search, query.strip())
    except Exception as e:
        logger.error("stock_search_em error: %s", e)
        return {"error": str(e), "items": []}
