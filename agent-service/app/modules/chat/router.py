from typing import Annotated

from langchain_core.messages import ChatMessage
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.sse import EventSourceResponse,ServerSentEvent
from fastapi import APIRouter, Depends, Request, Header
from app.infra.database import get_session
from .schema import ChatRequest
from .service import ChatService

router = APIRouter(prefix="/api/v1/chat", tags=["与AI对话接口"])


def get_chat_service(
    request: Request,
    session: AsyncSession = Depends(get_session)
):
    # 1.创建ChatService
    agent = request.app.state.agent
    return ChatService(session, agent)

@router.post("",response_class=EventSourceResponse)
async def chat(
    request: ChatRequest,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: ChatService=Depends(get_chat_service)
):
    # 1.调用
    # 生成器， yield 不断生成
    async for sse in service.chat_stream(user_id,request):
        yield sse

