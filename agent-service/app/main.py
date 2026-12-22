import sys
from pathlib import Path
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging,get_logger
from app.core.config import settings

# 集中注册所有 ORM 模型：必须在任何查询执行前 import，
# 否则外键指向的表（如 users）不在 metadata 中，会抛 NoReferencedTableError
import app.common.models_registry  # noqa: F401

# 日志配置
configure_logging(settings.logging.level)

# 获取日志记录器
logger = get_logger(__name__)

# 生命周期管理（预留）
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"【{settings.app.name}】应用启动中...")
    from app.infra.database import check_database, close_database
    from app.infra.checkpointer import init_checkpointer, close_checkpointer
    from app.agents.orchestrator import init_insurance_orchestrator
    from app.rag import close_rag
    try:
        # 初始化数据库
        await check_database()
        # 初始化checkpointer
        checkpointer=await init_checkpointer()
        # 初始化保险顾问Agent,并将其保存在FastAPI全局State中
        app.state.agent = await init_insurance_orchestrator(checkpointer)
        yield
    finally:
        logger.info("应用关闭中... ")
        # 关闭rag
        close_rag()
        # 关闭数据库连接池
        await close_database()
        # 关闭checkpointer
        await close_checkpointer()


# 初始化FastAPI应用
app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan
)

# 全局异常处理
@app.exception_handler(ApplicationError)
async def handle_application_error(
    request: Request,
    exc: ApplicationError, # 捕获到的异常（这里用自定义异常基类捕获，所有业务异常都会匹配到）
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, # 异常中自带status
        content={
            "code": exc.code,        # 异常中自带code
            "message": exc.message,  # 异常中自带message
        },
    )


from app.modules.product.router import router as product_router

# 创建 app 后注册路由
app.include_router(product_router)

from app.modules.chat_threads.router import router as chat_threads_router
app.include_router(chat_threads_router)

from app.modules.chat.router import router as chat_router_chat
app.include_router(chat_router_chat)

# 测试接口
@app.get("/healthy",summary="健康检测接口")
async def health() -> dict:
    logger.info("健康检测接口被调用")
    return {"status": "healthy"}

if __name__ == "__main__":
    import sys
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop= "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )