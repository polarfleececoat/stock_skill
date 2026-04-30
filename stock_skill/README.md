# stock_skill - A股股票查询工具包

基于**东方财富公开API**的A股股票实时行情查询工具，**无需任何API key**。

## 特性

- 🔍 **股票搜索** - 通过名称或关键词搜索A股股票
- 📈 **实时行情** - 查询股票实时价格、涨跌幅
- 🤖 **LLM增强**（可选）- 支持注入LLM函数，实现自然语言股票识别
- 🔒 **零配置** - 不包含任何配置文件，不会泄露API key
- 📦 **零依赖** - 仅使用Python标准库

## 安装

直接将 `stock_skill/` 目录复制到你的项目中即可，无需安装任何第三方依赖。

## 快速开始

### 基础用法（无需LLM）

```python
import asyncio
from stock_skill import StockSkill

async def main():
    skill = StockSkill()

    # 通过6位代码直接查询
    result = await skill.get_quote("600519")
    print(result)
    # 贵州茅台(600519) 现价：1800.0 元，涨跌：+15.0（+0.84%）

    # 通过名称查询
    result = await skill.query("贵州茅台")
    print(result)

    # 搜索股票
    items = await skill.search("平安")
    for item in items:
        print(f"{item['code']} - {item['name']}")

asyncio.run(main())
```

### 高级用法（带LLM增强）

```python
import asyncio
from stock_skill import StockSkill

# 定义你的LLM调用函数
async def my_llm_caller(messages: list[dict[str, str]]) -> str:
    """替换为你的LLM API调用（如OpenAI、DeepSeek等）"""
    # 例如：
    # import httpx
    # resp = await httpx.AsyncClient().post(
    #     "https://api.siliconflow.cn/v1/chat/completions",
    #     headers={"Authorization": "Bearer YOUR_KEY"},
    #     json={"model": "deepseek-ai/DeepSeek-V3.2", "messages": messages},
    # )
    # return resp.json()["choices"][0]["message"]["content"]
    pass

async def main():
    skill = StockSkill(llm_caller=my_llm_caller)

    result = await skill.query("贵州茅台股价多少")
    print(result)

    result = await skill.query("平安银行价格呢")
    print(result)

asyncio.run(main())
```

## API 参考

### StockSkill(llm_caller=None)

主类，提供股票查询功能。

| 参数 | 类型 | 说明 |
|------|------|------|
| llm_caller | Optional[Callable] | 可选的LLM调用函数，用于自然语言股票识别 |

### 方法

#### async query(text: str) -> StockResult

智能查询股票行情。支持股票名称、6位代码或自然语言描述。

#### async get_quote(code: str) -> StockResult

通过6位股票代码直接查询行情。

#### async search(query: str) -> list[dict]

搜索股票，返回匹配的股票列表。

### StockResult

查询结果数据类。

| 属性 | 类型 | 说明 |
|------|------|------|
| success | bool | 是否查询成功 |
| message | str | 格式化的结果消息 |
| data | dict | 原始行情数据（成功时） |

### 底层工具函数

```python
from stock_skill import stock_quote_em, stock_search_em

# 查询行情（secids: 0.代码=深圳，1.代码=上海）
data = await stock_quote_em("1.600519")

# 搜索股票
result = await stock_search_em("茅台")
```

## 项目结构

```
stock_skill/
├── __init__.py          # 包入口
├── stock_quote.py       # 东方财富行情查询工具
├── stock_search.py      # 东方财富股票搜索工具
├── stock_skill.py       # Skill封装（整合搜索+行情+LLM）
├── example.py           # 使用示例
├── requirements.txt     # 依赖说明（无第三方依赖）
└── README.md            # 本文档
```

## 安全说明

- ✅ **不包含任何配置文件**（无 config.yaml / .env 等）
- ✅ **不包含任何API key**
- ✅ **不硬编码任何敏感信息**
- ✅ LLM调用通过函数注入，由使用者自行管理密钥
- ✅ 东方财富接口为公开免费接口，无需认证

## 许可

MIT License
