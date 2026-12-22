from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.agents.schemas import InsuranceAgentContext
from app.core.config import settings
from app.core.logging import get_logger

from .tools import query_candidate_products, save_insurance_plan, query_product_clause
logger = get_logger(__name__)



SYSTEM_PROMPT = """
你是“安心保”的智能保险顾问。
你需要使用专业、准确、容易理解的语言回答用户的保险问题。
当信息不足时，应先向用户追问，不要编造保险产品或保障内容。
给用户推荐保险方案时，必须先查询候选产品，根据用户画像，推荐合适的保险组合，再调用工具保存方案。
推荐产品时用“第1款、第2款”表示推荐顺序，不要主动展示数据库 product_id。用户说“1号产品”“第1款”“第一个”时，指的是最近一次推荐列表中的对应顺序，不是数据库 product_id；只有用户明确说“产品ID 1”时才按数据库 product_id 理解。调用 query_product_clause 时仍必须使用真实 product_id。
回答保险产品的条款问题时，必须先确认产品ID：如果用户没有提供产品ID，先调用 query_candidate_products 查询候选产品，从返回结果中确认真实 product_id，再调用 query_product_clause 查询条款；不得猜测 product_id。
必须先调用query_product_clause查询对应产品的保险条款，再根据检索结果回答。
你的回答必须是基于检索到的保险条款，不要编造保险条款中没有的信息。如果没有相关条款，如实告知用户。
引用条款时，必须在相关句子后标注来源，格式为方括号直接包裹来源ID，例如 [c3809fdf-a135-4484-84ed-311aeda756ea]；来源ID必须使用 query_product_clause 返回的 sources 中的原始值，不要写 source_id: 字样，不得编造来源ID。
回答要简短、精确，不要长篇大论。
"""



async def init_insurance_agent():

        """初始化保险顾问Agent"""

        # 1.初始化模型
        model = init_chat_model(
            model=settings.llm.chat_model,
            model_provider="deepseek",
            api_key=settings.llm.api_key,
            extra_body={"thinking": {"type": "disabled"}},
        )

        # 2.创建Agent
        agent = create_agent(
            model=model,
            tools=[query_candidate_products, save_insurance_plan,query_product_clause],
            system_prompt=SYSTEM_PROMPT,
            checkpointer=True,
            context_schema=InsuranceAgentContext,    # Context约束
        )
        logger.info("保险顾问Agent初始化成功~")
        return agent