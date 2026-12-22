import json
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage

CLAUSE_TOOL_NAME = "query_product_clause"
CITATION_FOOTER_MARKER = "\n\n参考条款：\n"


def serialize_clause_tool_result(chunks: list) -> str:
    """Serialize retrieved parent chunks for both the LLM and citation extraction."""

    if not chunks:
        return "没有查询到相关保险条款。"

    sources = [clause_source(chunk) for chunk in chunks]
    text = "\n\n".join(
        f"章节：{' > '.join(chunk.section_path)}\n"
        f"内容：{chunk.content}\n"
        f"来源ID：{chunk.id}"
        for chunk in chunks
    )
    return json.dumps(
        {"sources": sources, "text": text},
        ensure_ascii=False,
    )


def clause_source(chunk: Any) -> dict[str, Any]:
    """Convert a ParentChunk-like object to the frontend citation source shape."""

    return {
        "source_id": str(chunk.id),
        "clause_name": chunk.clause_name,
        "document_name": chunk.clause_name,
        "section_path": list(chunk.section_path or []),
        "content": chunk.content,
        "product_id": chunk.product_id,
    }


def extract_clause_sources(messages: list[BaseMessage]) -> list[dict[str, Any]]:
    """Extract and deduplicate clause sources from tool messages in order."""

    sources: dict[str, dict[str, Any]] = {}
    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        if message.name not in (None, CLAUSE_TOOL_NAME):
            continue
        for source in _parse_sources(message.content):
            source_id = source.get("source_id")
            if source_id:
                sources[str(source_id)] = {
                    **source,
                    "source_id": str(source_id),
                }
    return list(sources.values())


def current_turn_messages(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Return messages after the latest user message."""

    for index in range(len(messages) - 1, -1, -1):
        if isinstance(messages[index], HumanMessage):
            return messages[index + 1 :]
    return messages


def final_ai_text(messages: list[BaseMessage]) -> str:
    """Return the last normal assistant answer, skipping tool-call messages."""

    for message in reversed(messages):
        if isinstance(message, AIMessage) and not message.tool_calls and message.text:
            return message.text
    return ""


def citation_footer(answer: str, sources: list[dict[str, Any]]) -> str:
    """Build a deduplicated footer for documents the model omitted."""

    grouped: dict[str, list[dict[str, Any]]] = {}
    for source in sources:
        source_id = source.get("source_id")
        if not source_id:
            continue
        key = (
            source.get("document_name")
            or source.get("clause_name")
            or source_id
        )
        grouped.setdefault(str(key), []).append(source)

    missing = [
        group[0]
        for group in grouped.values()
        if not any(
            source.get("source_id") in answer
            for source in group
        )
    ]
    if not missing:
        return ""
    lines = [
        f"- [{source['source_id']}] "
        f"{source.get('document_name') or source.get('clause_name') or '保险条款'}"
        for source in missing
    ]
    return CITATION_FOOTER_MARKER + "\n".join(lines)


def strip_citation_footer(answer: str) -> str:
    """Remove an old generated reference footer before rebuilding it."""

    marker_index = answer.rfind(CITATION_FOOTER_MARKER)
    if marker_index < 0:
        return answer
    footer = answer[marker_index + len(CITATION_FOOTER_MARKER) :]
    lines = [line for line in footer.splitlines() if line.strip()]
    if lines and all(line.startswith("- [") and "] " in line for line in lines):
        return answer[:marker_index].rstrip()
    return answer


def ensure_source_citations(
    answer: str,
    sources: list[dict[str, Any]],
) -> str:
    """Rebuild citations with one footer entry per document."""

    answer = strip_citation_footer(answer)
    footer = citation_footer(answer, sources)
    return answer + footer if footer else answer


def _parse_sources(content: Any) -> list[dict[str, Any]]:
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    if isinstance(content, dict):
        data = content
    elif isinstance(content, str):
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            return []
    else:
        return []

    sources = data.get("sources") if isinstance(data, dict) else None
    if not isinstance(sources, list):
        return []
    return [source for source in sources if isinstance(source, dict)]
