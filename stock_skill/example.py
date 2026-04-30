"""
stock_skill 使用示例

演示三种使用方式：
1. 通过股票代码直接查询
2. 通过股票名称搜索+查询
3. 自然语言查询（带LLM增强）
"""

import asyncio
from stock_skill import StockSkill


async def example_basic():
    """基础用法：直接查询和搜索"""
    skill = StockSkill()

    # 1. 通过6位代码直接查询
    print("=" * 50)
    print("【直接查询代码】")
    result = await skill.get_quote("600519")
    print(f"  结果: {result}")

    # 2. 通过自然语言查询（无LLM，仅靠搜索匹配）
    print("\n【自然语言查询 - 无LLM】")
    result = await skill.query("贵州茅台")
    print(f"  结果: {result}")

    # 3. 搜索股票
    print("\n【搜索股票】")
    items = await skill.search("平安")
    for item in items:
        print(f"  {item['code']} - {item['name']}")


async def example_with_llm():
    """高级用法：带LLM增强的自然语言查询

    注意：此示例中的 llm_caller 是一个占位函数，
    实际使用时请替换为真实的LLM API调用。
    """
    # ---- 替换为你的LLM调用实现 ----
    async def my_llm_caller(messages: list[dict[str, str]]) -> str:
        """
        这是一个示例LLM调用函数。
        实际使用时，请替换为调用你的LLM API（如OpenAI、DeepSeek等）。

        Args:
            messages: OpenAI格式的消息列表
        Returns:
            LLM的响应文本
        """
        # 示例：这里返回一个模拟的JSON响应
        # 实际实现中，你应该调用真实的LLM API
        user_msg = messages[-1]["content"] if messages else ""
        if "茅台" in user_msg:
            return '{"codes":[],"names":["贵州茅台"]}'
        elif "平安" in user_msg:
            return '{"codes":[],"names":["平安银行"]}'
        elif "688018" in user_msg:
            return '{"codes":["688018"],"names":["乐鑫科技"]}'
        return '{"codes":[],"names":[]}'

    skill = StockSkill(llm_caller=my_llm_caller)

    # 自然语言查询
    print("=" * 50)
    print("【自然语言查询 - 带LLM】")

    queries = [
        "贵州茅台股价多少",
        "平安银行价格呢",
        "688018现在多少钱",
    ]
    for q in queries:
        result = await skill.query(q)
        print(f"  问: {q}")
        print(f"  答: {result}\n")


async def main():
    print("===== stock_skill 使用示例 =====\n")

    print(">>> 基础用法（无需LLM，无需API key）")
    await example_basic()

    print("\n>>> 高级用法（带LLM增强）")
    await example_with_llm()


if __name__ == "__main__":
    asyncio.run(main())
