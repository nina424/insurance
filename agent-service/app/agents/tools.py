from decimal import Decimal

from langchain.tools import ToolRuntime, tool

from fastapi.encoders import jsonable_encoder
from sqlalchemy import text

from app.agents.citations import serialize_clause_tool_result
from app.agents.schemas import InsuranceAgentContext
from app.infra.database import AsyncSessionFactory
from app.modules.insurance_plan.schemas import InsurancePlanCreate
from app.modules.insurance_plan.service import InsurancePlanService
from app.modules.product.service import ProductService


@tool
async def query_candidate_products(
    categories: list[str],
    premium_min: Decimal | None = None,
    limit_per_category: int = 5,
) -> list[dict]:
    """根据险种和保费条件查询可用于推荐的候选保险产品。

    当用户咨询具体保险产品或需要保险产品推荐时使用。

    Args:
        categories: 产品分类列表，可选值为 medical、
            critical_illness、life、accident。
        premium_min: 最低保费上限，可选参数，只返回最低保费小于该值的产品。
        limit_per_category: 每个险种最多返回的产品数量，可选参数，默认5。
    """

    async with AsyncSessionFactory() as session:
        service = ProductService(session)
        products = await service.list_candidates(
            categories=categories,
            premium_min=premium_min,
            limit_per_category=limit_per_category,
        )
    # 把结果转为JSON返回给LLM，方便LLM阅读
    return jsonable_encoder(products)

@tool
async def save_insurance_plan(
    plan: InsurancePlanCreate,
    runtime: ToolRuntime[InsuranceAgentContext],
) -> dict[str, str]:
    """
    保存当前用户的保险推荐方案。
    当你查询完候选产品后，根据用户画像、候选产品生成保险组合方案，保存到数据库
    """

    async with AsyncSessionFactory() as session:
        service = InsurancePlanService(session)
        plan_id = await service.create_plan(
            user_id=runtime.context.user_id,
            data=plan,
        )

    return {
        "plan_id": str(plan_id),
        "message": "保险方案保存成功",
    }


@tool
async def query_my_claims(
    runtime: ToolRuntime[InsuranceAgentContext],
) -> list[dict]:
    """查询当前用户最近 10 条理赔案件及处理进度。

    当用户询问自己的理赔进度、理赔记录、理赔金额或案件状态时使用。
    """

    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                SELECT
                    c.id,
                    c.claim_number,
                    c.claim_type,
                    c.amount,
                    c.description,
                    c.status AS claim_status,
                    c.submitted_at,
                    c.updated_at,
                    p.policy_number,
                    p.status AS policy_status,
                    pr.name AS product_name
                FROM claims c
                LEFT JOIN policies p ON p.id = c.policy_id
                LEFT JOIN products pr ON pr.id = c.product_id
                WHERE c.user_id = :user_id
                ORDER BY c.updated_at DESC
                LIMIT 10
                """
            ),
            {"user_id": runtime.context.user_id},
        )
        claims = [dict(row._mapping) for row in result]

    return jsonable_encoder(claims)


@tool
async def query_my_policies(
    runtime: ToolRuntime[InsuranceAgentContext],
) -> list[dict]:
    """查询当前用户最近 10 份保单及保单状态。

    当用户询问自己的保单、保障是否有效或理赔对应的保单时使用。
    """

    async with AsyncSessionFactory() as session:
        result = await session.execute(
            text(
                """
                SELECT
                    p.id,
                    p.policy_number,
                    p.status AS policy_status,
                    p.effective_at,
                    p.expires_at,
                    p.product_id,
                    pr.name AS product_name
                FROM policies p
                LEFT JOIN products pr ON pr.id = p.product_id
                WHERE p.user_id = :user_id
                ORDER BY p.effective_at DESC
                LIMIT 10
                """
            ),
            {"user_id": runtime.context.user_id},
        )
        policies = [dict(row._mapping) for row in result]

    return jsonable_encoder(policies)


@tool
async def query_product_clause(
        query: str,
        k: int,
        product_id: int,
) -> str:
    """查询指定保险产品的条款内容。

    Args:
        query: 需要从保险条款中查询的问题。
        product_id: 保险产品ID。
    """
    from app.rag import retriever

    chunks = await retriever.retrieve(query, k, product_id)
    return serialize_clause_tool_result(chunks)