from uuid import UUID

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# 0.创建checkpointer专用连接池
checkpoint_pool = AsyncConnectionPool(
    conninfo=settings.db.checkpointer_url,
    min_size=1,  # 池最小连接数
    max_size=5,  # 池最大连接数
    kwargs={
        "autocommit": True,  # 自动提交事务
        "prepare_threshold": 0,  # 不做预准备sql
        "row_factory": dict_row,  # 查询结果以dict返回
    },
    open=False,  # 不自动创建连接
)

# 全局单例：初始化后保存，供路由/服务复用（删除会话时要清 checkpoint）
_checkpointer: AsyncPostgresSaver | None = None


# 初始化连接
async def init_checkpointer() -> AsyncPostgresSaver:
    """初始化checkpointer"""

    global _checkpointer

    # 1.初始化连接池
    await checkpoint_pool.open()  # 初始化连接
    await checkpoint_pool.wait()  # 等待连接池就绪

    # 2.创建checkpointer
    checkpointer = AsyncPostgresSaver(checkpoint_pool)
    await checkpointer.setup()
    _checkpointer = checkpointer
    logger.info("Checkpointer初始化成功~✅️")
    return checkpointer


def get_checkpointer() -> AsyncPostgresSaver:
    """获取已初始化的 checkpointer 单例"""
    if _checkpointer is None:
        raise RuntimeError("Checkpointer 尚未初始化，请检查应用启动流程")
    return _checkpointer


async def delete_thread_checkpoints(thread_id: UUID | str) -> None:
    """删除某个会话在 checkpointer 里的全部状态（消息历史）。

    注意：删除 chat_threads 记录只是删了会话元数据，
    LangGraph 的消息历史存在 checkpoints / checkpoint_blobs / checkpoint_writes 三张表里，
    必须调用 adelete_thread 才能真正清理，否则历史会残留（且可能带出悬空的 tool_calls）。
    """
    await get_checkpointer().adelete_thread(str(thread_id))
    logger.info("会话checkpoint已清理", thread_id=str(thread_id))


# 关闭连接池
async def close_checkpointer() -> None:
    """关闭Checkpointer连接池"""

    global _checkpointer

    await checkpoint_pool.close()
    _checkpointer = None
    logger.info("Checkpointer连接池已关闭")
