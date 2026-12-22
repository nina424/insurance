from collections.abc import AsyncIterator

from fastapi.sse import ServerSentEvent
from langchain_core.messages import HumanMessage,AIMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.citations import (
    citation_footer,
    current_turn_messages,
    extract_clause_sources,
    final_ai_text,
)
from app.agents.schemas import InsuranceAgentContext
from app.modules.chat.schema import ChatRequest
from app.modules.chat_threads.exceptions import ChatThreadNotFound
from app.modules.chat_threads.repository import ChatThreadRepository




class ChatService:
    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def chat_stream(
        self,
        user_id: int,
        request: ChatRequest,
    ) -> str:
        # 1.校验会话是否属于当前用户
        thread = await self.repository.find_owned(
            request.thread_id,
            user_id,
        )
        if thread is None:
            raise ChatThreadNotFound()

        # 2.调用Agent
        # 2.1.消息输入
        _input = {"messages": [HumanMessage(content=request.message)]}
        # 2.2.会话ID
        config = {"configurable": {"thread_id": str(request.thread_id)}}
        # 2.3.上下文
        context = InsuranceAgentContext(user_id=user_id)

        # 2.4.调用
        stream = await self.agent.astream_events(_input, config,context=context,version="v3")

        # async for message in stream.messages:
        #     async for chunk in message.text:
        #         yield ServerSentEvent(data=chunk, event="message")
        async for event in stream:
            method = event['method']
            # 判断事件类型，可以是messages、interrupts等等
            if method == 'messages':
                data = event['params']['data'][0]
                if isinstance(data, AIMessage):
                    yield ServerSentEvent(data=data.text, event="message")
                elif data.get('delta') and data['delta'].get('text'):
                    yield ServerSentEvent(data=data['delta'].get('text'), event="message")

        # 本轮回答如果使用了条款检索，补充引用溯源信息。
        snapshot = await self.agent.aget_state(config)
        turn_messages = current_turn_messages(snapshot.values.get("messages", []))
        sources = extract_clause_sources(turn_messages)
        if sources:
            footer = citation_footer(final_ai_text(turn_messages), sources)
            if footer:
                yield ServerSentEvent(data=footer, event="message")
            yield ServerSentEvent(
                data={"clause_sources": sources},
                event="additional_info",
            )
        yield ServerSentEvent(data="end", event="done")

        #  uv add aiostream
        # # 2.3.只读取消息中的文本增量
        # async def stream_messages():
        #     async for message in stream.messages:
        #         async for text in message.text:
        #             yield ServerSentEvent(data=text, event="message")
        #
        # # 2.4.判断是否有subgraphs事件
        # async def stream_subgraphs():
        #     async for sub_stream in stream.subgraphs:
        #         async for message in sub_stream.messages:
        #             async for text in message.text:
        #                 yield ServerSentEvent(data=text, event="message")
        #
        # # 2.5.合并Message处理和subgraphs事件处理
        # merged = astream.merge(stream_messages(), stream_subgraphs())
        # async with merged.stream() as streamer:
        #     async for event in streamer:
        #         yield event

