"""RAG 知识库构建脚本。

流程：
    1. 初始化 Embedding 模型（Ollama qwen3-embedding:0.6b）
    2. 初始化 Milvus VectorStore（不存在会自动创建 collection）
    3. 初始化 RAGPipeline
    4. 查询 products 表里的全部产品
    5. 逐个产品执行 pipeline.ingest()：解析条款 → 优化 Markdown → 父子块切分
       → 子块入 Milvus、父块入 PostgreSQL

用法（在 agent-service 目录下）：
    .venv\\Scripts\\python.exe scripts\\ingest_rag.py
"""

import asyncio
import sys
from pathlib import Path

# 让脚本可以直接运行：把项目根目录（agent-service）加入 sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langchain_milvus import BM25BuiltInFunction, Milvus
from langchain_ollama import OllamaEmbeddings

from app.core.config import settings
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.modules.product.service import ProductService
from app.rag.pipeline import RAGPipeline

logger = get_logger(__name__)


async def main() -> None:
    # 1. 初始化 Embedding 模型
    embeddings = OllamaEmbeddings(
        model="qwen3-embedding:0.6b",
        dimensions=1024,
    )

    # 2. 初始化 VectorStore（collection 不存在时会自动创建）
    vector_store = Milvus(
        embedding_function=embeddings,
        collection_name="insurance_collection",
        builtin_function=BM25BuiltInFunction(analyzer_params={"type": "chinese"}),
        vector_field=["dense", "sparse"],
        connection_args={"uri": settings.rag.milvus_url},
        auto_id=True,
    )

    # 3. 初始化 Pipeline
    pipeline = RAGPipeline(vector_store)

    try:
        # 4. 查询全部产品
        async with AsyncSessionFactory() as session:
            products = await ProductService(session).list_products()

        logger.info(f"查询到 {len(products)} 个产品，开始构建知识库")

        # 5. 逐个产品构建知识库
        for index, product in enumerate(products, start=1):
            logger.info(f"[{index}/{len(products)}] 正在处理：{product.name}")
            await pipeline.ingest(product)

        logger.info("RAG 知识库构建完成")
    finally:
        # 6. 释放资源
        pipeline.close()
        vector_store.client.close()


if __name__ == "__main__":
    asyncio.run(main())
