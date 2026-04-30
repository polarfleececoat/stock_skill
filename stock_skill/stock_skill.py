"""
StockSkill - A股股票查询技能封装

将股票搜索、行情查询、自然语言解析整合为一个独立的技能模块。
不包含任何配置文件或API key，LLM调用通过回调函数注入。

使用方式：
    skill = StockSkill()
    result = await skill.query("贵州茅台股价")

    # 或者带LLM增强：
    skill = StockSkill(llm_caller=my_llm_function)
    result = await skill.query("平安银行价格呢")
"""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable, Optional

from .stock_quote import stock_quote_em
from .stock_search import stock_search_em

logger = logging.getLogger("stock_skill")

# LLM调用函数类型：接收 messages 列表，返回响应文本
LLMCaller = Callable[[list[dict[str, str]]], Awaitable[str]]


@dataclass
class StockResult:
    """股票查询结果"""
    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        return self.message


def _code_to_secids(code: str) -> str:
    """将6位股票代码转换为东方财富secids格式。"""
    if code.startswith("6"):
        return f"1.{code}"  # 上海
    return f"0.{code}"  # 深圳


def _extract_code_from_text(text: str) -> Optional[str]:
    """从文本中提取6位股票代码。"""
    m = re.search(r"\b(\d{6})\b", text)
    return m.group(1) if m else None


def _clean_query(text: str) -> str:
    """清理用户输入，提取可能的股票名称关键词。"""
    query = re.sub(r"[，,。.\s]+", "", text)
    query = re.sub(
        r"(股票|股价|价格|行情|报价|涨跌|多少|是多少|呢|现在|最新|查询|一下|？|\?)",
        "",
        query,
    )
    return query.strip()


# 默认的LLM系统提示词
_LLM_SYSTEM_PROMPT = """你是一个信息抽取器。请从用户输入中抽取可能的A股股票"名称"和"6位代码"。
要求：
1) 只返回严格JSON对象，格式固定为：{"codes":["688018"],"names":["乐鑫科技"]}
2) codes 可以为空数组，但若用户输入明显在问某只股票（例如"平安银行价格呢""乐鑫股价多少"），names 必须尽量给出股票名称（不要包含"股价/价格/多少/呢/？"等无关词）。
3) 若确实无法判断具体股票，则返回 {"codes":[],"names":[]}。
不要输出任何解释、不要使用 Markdown code fence。"""


class StockSkill:
    """
    A股股票查询技能。

    Args:
        llm_caller: 可选的LLM调用函数，用于从自然语言中提取股票名称/代码。
                    签名: async def llm_caller(messages: list[dict]) -> str
                    如果不提供，则仅支持通过6位代码或精确名称查询。
    """

    def __init__(self, llm_caller: Optional[LLMCaller] = None):
        self._llm_caller = llm_caller

    async def _extract_with_llm(self, text: str) -> tuple[Optional[str], str]:
        """
        使用LLM从文本中提取股票代码或名称。

        Returns:
            (secids, query) - secids不为None表示找到了代码，否则用query去搜索
        """
        if not self._llm_caller:
            return None, text

        messages = [
            {"role": "system", "content": _LLM_SYSTEM_PROMPT},
            {"role": "user", "content": text or "查询股票"},
        ]
        try:
            resp = await self._llm_caller(messages)
            logger.info("llm_extract raw=%s", resp[:400])
            m = re.search(r"\{[\s\S]*\}", resp)
            obj = json.loads(m.group(0) if m else resp)
            codes = obj.get("codes") or []
            names = obj.get("names") or []

            # 优先使用代码
            for c in codes:
                if re.fullmatch(r"\d{6}", str(c)):
                    return _code_to_secids(str(c)), ""

            # 其次使用名称
            if names:
                return None, str(names[0])
        except Exception as e:
            logger.warning("llm_extract failed: %s", e)

        return None, text

    async def _resolve_secids(self, text: str) -> tuple[Optional[str], StockResult | None]:
        """
        从用户输入解析出secids。

        Returns:
            (secids, error_result) - secids为None时error_result不为None
        """
        # 1. 直接提取6位代码
        code = _extract_code_from_text(text)
        if code:
            return _code_to_secids(code), None

        # 2. 尝试LLM提取
        secids, query = await self._extract_with_llm(text)
        if secids:
            return secids, None

        # 3. 清理查询词并搜索
        if query == text:
            query = _clean_query(text)
        if not query:
            query = text

        logger.info("stock_search query=%s", query)
        search_result = await stock_search_em(query)
        items = search_result.get("items") or []

        for it in items:
            c = (it.get("code") or "").strip()
            if re.fullmatch(r"\d{6}", c):
                return _code_to_secids(c), None

        # 未找到
        return None, StockResult(
            success=False,
            message="没有找到匹配的股票代码，请提供更精确的名称或6位代码。",
        )

    async def query(self, text: str) -> StockResult:
        """
        查询股票行情。

        Args:
            text: 用户输入，可以是股票名称、6位代码或自然语言描述。
                  例如："贵州茅台"、"600519"、"贵州茅台股价多少"

        Returns:
            StockResult 包含查询结果或错误信息。
        """
        text = (text or "").strip()
        if not text:
            return StockResult(success=False, message="请输入股票名称或代码。")

        secids, error = await self._resolve_secids(text)
        if error:
            return error

        # 查询行情
        data = await stock_quote_em(secids)
        if not data or data.get("error"):
            err = data.get("error") if isinstance(data, dict) else "查询失败"
            return StockResult(
                success=False,
                message=f"查询失败：{err}",
            )

        name = data.get("name") or ""
        code = data.get("code") or ""
        price = data.get("price")
        change = data.get("change")
        pct = data.get("pct")

        if price is not None and change is not None and pct is not None:
            sign = "+" if change >= 0 else ""
            msg = f"{name}({code}) 现价：{price} 元，涨跌：{sign}{change}（{sign}{round(pct, 2)}%）"
        else:
            msg = f"{name}({code}) 数据获取成功，但字段不完整：{data}"

        return StockResult(
            success=True,
            message=msg,
            data=data,
        )

    async def search(self, query: str) -> list[dict[str, Any]]:
        """
        搜索股票（仅搜索，不查询行情）。

        Args:
            query: 搜索关键词

        Returns:
            股票列表 [{"code": "600519", "name": "贵州茅台", "market": ...}, ...]
        """
        result = await stock_search_em(query)
        return result.get("items") or []

    async def get_quote(self, code: str) -> StockResult:
        """
        通过6位股票代码直接查询行情。

        Args:
            code: 6位股票代码，如 "600519"

        Returns:
            StockResult
        """
        code = (code or "").strip()
        if not re.fullmatch(r"\d{6}", code):
            return StockResult(success=False, message="请输入有效的6位股票代码。")

        secids = _code_to_secids(code)
        data = await stock_quote_em(secids)
        if not data or data.get("error"):
            err = data.get("error") if isinstance(data, dict) else "查询失败"
            return StockResult(success=False, message=f"查询失败：{err}")

        name = data.get("name") or ""
        price = data.get("price")
        change = data.get("change")
        pct = data.get("pct")

        if price is not None and change is not None and pct is not None:
            sign = "+" if change >= 0 else ""
            msg = f"{name}({code}) 现价：{price} 元，涨跌：{sign}{change}（{sign}{round(pct, 2)}%）"
        else:
            msg = f"{name}({code}) 数据获取成功，但字段不完整：{data}"

        return StockResult(success=True, message=msg, data=data)
