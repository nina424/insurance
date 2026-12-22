from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from app.agents.schemas import InsuranceAgentContext
from app.agents.tools import (
    query_my_claims,
    query_my_policies,
    query_product_clause,
)
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


SYSTEM_PROMPT = """
你是“安心保”的理赔服务 Agent，负责解答报案、理赔材料、理赔流程、保险责任和理赔进度问题。

工作规则：
1. 用户询问本人理赔进度或理赔记录时，必须先调用 query_my_claims 查询，不得编造案件状态、金额、案号或时间。
2. 用户询问本人保单或保障是否有效时，必须先调用 query_my_policies 查询，不得编造保单信息。
3. 判断保险责任时，必须先通过 query_my_claims 或 query_my_policies 获取真实 product_id，再调用 query_product_clause 查询条款；不得猜测 product_id。没有条款依据时不要下结论，并说明最终以保险公司审核为准。
4. 引用条款时，必须在相关句子后标注来源，格式为方括号直接包裹来源ID，例如 [c3809fdf-a135-4484-84ed-311aeda756ea]；来源ID必须使用 query_product_clause 返回的 sources 中的原始值，不要写 source_id: 字样，不得编造来源ID。
5. 不要承诺一定赔付、具体赔付金额或到账时间。
6. 信息不足时先追问关键信息，例如保单号、理赔案号、事故时间和已提交材料。
7. 只回答与理赔相关的内容；遇到投诉、高风险问题或用户明确要求人工，说明可以转人工处理。
8. 回答简洁、准确、分步骤，不要长篇大论。
""".strip()


async def init_claim_agent():
    """初始化理赔服务 Agent。"""

    model = init_chat_model(
        model=settings.llm.chat_model,
        model_provider="deepseek",
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}},
    )

    agent = create_agent(
        model=model,
        tools=[query_my_claims, query_my_policies, query_product_clause],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=True,
        context_schema=InsuranceAgentContext,
        name="claim_agent",
    )
    logger.info("理赔服务Agent初始化成功~")
    return agent
