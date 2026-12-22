from uuid import UUID

from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agents.citations import ensure_source_citations, extract_clause_sources
from app.infra.checkpointer import delete_thread_checkpoints

from .exceptions import ChatThreadNotFound
from .models import ChatThread
from .repository import ChatThreadRepository
from .schemas import ChatHistoryResponse, ChatMessageResponse

class ChatThreadService:

    def __init__(self, session: AsyncSession,agent: CompiledStateGraph,):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def add(self, user_id: int, title: str) -> ChatThread:
        # 用上下文管理，开启事务，执行完自动commit，异常自动rollback
        async with self.session.begin():
            chat_thread = ChatThread(user_id=user_id, title=title)
            await self.repository.add(chat_thread)
            # id(uuid4 客户端生成) 在 flush 时写入；created_at/updated_at 是数据库默认值，
            # 必须 flush 让数据库返回，否则后面读取会触发异步环境下的隐式 IO 报错
            await self.session.flush()
        # 事务已提交，补读一次拿到数据库里最终的值（时间戳）
        await self.session.refresh(chat_thread)
        return chat_thread

    async def list_by_user(self, user_id: int) -> list[ChatThread]:
        return await self.repository.list_by_user(user_id)

    async def rename(self, id: UUID, user_id: int, title: str) -> ChatThread:
        async with self.session.begin():
            # 校验会话是否存在且属于当前用户（id 在前、user_id 在后，和 repository 一致）
            chat_thread = await self.repository.find_owned(id, user_id)
            if not chat_thread:
                raise ChatThreadNotFound()
            # 更新标题；updated_at 有 onupdate，flush 后由数据库刷新
            chat_thread.title = title
            await self.session.flush()
        # 提交后重新读取，保证返回给前端的是数据库里的最终值
        await self.session.refresh(chat_thread)
        return chat_thread

    async def delete(
            self,
            thread_id: UUID,
            user_id: int,
    ) -> None:
        async with self.session.begin():
            # 1.校验会话归属
            thread = await self.repository.find_owned(thread_id, user_id)
            if thread is None:
                raise ChatThreadNotFound()
            # 2.删除数据库会话记录
            await self.repository.delete(thread)

        # 3.事务提交后清理 Agent 的消息历史（checkpoints / checkpoint_blobs / checkpoint_writes）
        #   注意必须用异步方法 adelete_thread，同步的 delete_thread 在异步连接池上会报错；
        #   放在事务外：数据库删除失败时不会误删历史
        await delete_thread_checkpoints(thread_id)

    async def get_chat_history(self, user_id: int, thread_id: UUID)-> ChatHistoryResponse:
        # 1.校验会话归属
        thread = await self.repository.find_owned(thread_id, user_id)
        if thread is None:
            raise ChatThreadNotFound()

        # 2.读取Agent最新状态
        config = {"configurable": {"thread_id": str(thread_id)}}
        snapshot = await self.agent.aget_state(config)

        # 3.只保留用户消息和AI消息
        # values=state_snapshot.values
        # if not values["messages"]:
        #     return ChatHistoryResponse(
        #         thread_id=thread_id,
        #         messages=[]
        #     )
        messages = []
        pending_tool_messages = []
        for message in snapshot.values.get("messages", []):
            if isinstance(message, HumanMessage):
                pending_tool_messages = []
                if message.text:
                    messages.append(
                        ChatMessageResponse(
                            role="user",
                            content=message.text,
                        )
                    )
            elif isinstance(message, ToolMessage):
                pending_tool_messages.append(message)
            elif isinstance(message, AIMessage):
                if message.tool_calls or not message.text:
                    continue

                sources = extract_clause_sources(pending_tool_messages)
                content = ensure_source_citations(message.text, sources)
                additional_info = (
                    {"clause_sources": sources}
                    if sources
                    else None
                )
                messages.append(
                    ChatMessageResponse(
                        role="assistant",
                        content=content,
                        additional_info=additional_info,
                    )
                )
                pending_tool_messages = []

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
        )
        await self.agent.aget_state()