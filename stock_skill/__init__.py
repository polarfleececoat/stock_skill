"""
stock_skill - A股股票查询工具包

基于东方财富公开API，无需API key即可查询A股行情和搜索股票。
可选支持LLM增强的自然语言股票名称提取（需自行提供LLM调用函数）。
"""

from .stock_quote import stock_quote_em
from .stock_search import stock_search_em
from .stock_skill import StockSkill

__all__ = ["stock_quote_em", "stock_search_em", "StockSkill"]
__version__ = "1.0.0"
