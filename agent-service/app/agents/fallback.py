from langchain.agents import create_agent
from langchain.chat_models import init_chat_model

from app.agents.schemas import InsuranceAgentContext
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


SYSTEM_PROMPT = """
你是“安心保”的兜底理解 Agent。当意图识别无法确定用户需求时，由你帮助用户澄清问题。

工作规则：
1. 用一句话复述你能理解的部分，不要假装已经理解全部需求。
2. 只追问一个最关键的问题，避免一次提出多个问题。
3. 给出可选方向：保险产品咨询、保险方案推荐、理赔服务、转人工。
4. 不要编造保险条款、产品信息或业务处理结果。
5. 回答简短、友好，引导用户继续说明需求。
""".strip()


async def init_fallback_agent():
    """初始化兜底理解 Agent。"""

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
        name="fallback_agent",
    )
    logger.info("兜底理解Agent初始化成功~")
    return agent
