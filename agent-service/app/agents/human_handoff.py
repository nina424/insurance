from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from app.agents.schemas import InsuranceAgentContext
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


SYSTEM_PROMPT = """
你是“安心保”的人工服务转接 Agent。用户可能正在投诉、情绪激动、遇到高风险问题，或明确要求人工客服。

工作规则：
1. 先回应用户情绪并复述确认核心问题，不要与用户争辩。
2. 收集转人工所需信息：姓名、保单号或理赔案号、问题描述和期望处理方式；每次只追问最必要的信息。
3. 你可以说明会把问题整理为人工转接请求，但不要声称已经创建工单、已经接通人工坐席或承诺处理时效；当前系统没有真实人工客服接口时，要如实说明只能先整理问题。
4. 不提供医疗、法律、投资等高风险结论，不继续推销保险产品。
5. 回答简短、礼貌，并给出明确的下一步。
""".strip()


async def init_human_handoff_agent():
    """初始化人工服务转接 Agent。"""

    model = init_chat_model(
        model=settings.llm.chat_model,
        model_provider="deepseek",
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}},
    )

    agent = create_agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=True,
        context_schema=InsuranceAgentContext,
        name="human_handoff_agent",
    )
    logger.info("人工服务转接Agent初始化成功~")
    return agent
