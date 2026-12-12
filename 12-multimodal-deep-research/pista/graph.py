from typing import Literal, NotRequired

from config import chat_model
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from openai import OpenAIError
from prompts import SYSTEM_PROMPT
from research import (
    extract_research_sources,
    poll_research,
    start_research,
)
from tools import find_educational_resource, request_deep_research


class PistaState(MessagesState):
    """Conversation state with background research information."""

    research_id: NotRequired[str]
    research_query: NotRequired[str]
    research_status: NotRequired[str]
    research_result: NotRequired[str]
    research_sources: NotRequired[list[dict[str, str]]]
    resume_research: NotRequired[bool]


chat_model_with_tools = chat_model.bind_tools(
    [find_educational_resource, request_deep_research],
    parallel_tool_calls=False,
)


def chat_node(state: PistaState) -> dict:
    messages: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]

    for message in state["messages"]:
        if isinstance(message, HumanMessage):
            content = message.text

            image_text = message.additional_kwargs.get("image_text")
            audio_text = message.additional_kwargs.get("audio_text")

            if image_text:
                content += (
                    f"\n\n[Content extracted from the attached image]\n{image_text}"
                )

            if audio_text:
                content += f"\n\n[Transcription of the attached audio]\n{audio_text}"

            messages.append(HumanMessage(content=content))
        else:
            messages.append(message)

    response = chat_model_with_tools.invoke(messages)

    return {"messages": [response]}


def route_chat(
    state: PistaState,
) -> Literal["tools", "start_research", "__end__"]:
    """Route the conversation according to the requested tool."""
    last_message = state["messages"][-1]

    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        if last_message.tool_calls[0]["name"] == request_deep_research.name:
            return "start_research"

        return "tools"

    return "__end__"


def start_research_node(state: PistaState) -> dict:
    """Start a background research task and store its identifier."""
    last_message = state["messages"][-1]

    if not isinstance(last_message, AIMessage):
        raise TypeError("Expected an AI message with a tool call.")

    tool_call = last_message.tool_calls[0]

    try:
        if state.get("research_status") == "pending":
            raise ValueError("A research task is already pending in this conversation.")

        query = request_deep_research.invoke(tool_call["args"])
        response_id = start_research(query)

    except (ValueError, OpenAIError) as exc:
        return {
            "messages": [
                ToolMessage(
                    content=f"Unable to start research: {exc}",
                    tool_call_id=tool_call["id"] or "",
                    status="error",
                ),
                AIMessage(
                    content=(
                        "No he podido iniciar una nueva investigación. "
                        "Si ya tienes una investigación pendiente, "
                        "puedes consultarla con /research-status."
                    ),
                ),
            ],
        }

    return {
        "research_id": response_id,
        "research_query": query,
        "research_status": "pending",
        "research_result": "",
        "research_sources": [],
        "messages": [
            ToolMessage(
                content=f"Research started with ID: {response_id}",
                tool_call_id=tool_call["id"] or "",
            ),
        ],
    }


def poll_research_node(state: PistaState) -> dict:
    """Retrieve the result of an existing research task."""
    response_id = state.get("research_id")

    if not response_id or state.get("research_status") != "pending":
        return {}

    try:
        response = poll_research(response_id)
    except OpenAIError:
        return {
            "messages": [
                AIMessage(
                    content=(
                        "No he podido consultar la investigación. "
                        "Puedes volver a intentarlo con /research-status."
                    ),
                ),
            ],
        }

    if response is None:
        return {
            "messages": [
                AIMessage(
                    content=(
                        "La investigación sigue pendiente. "
                        "Puedes consultar su estado con /research-status."
                    ),
                ),
            ],
        }

    if response.status == "completed":
        result = response.output_text
        sources = extract_research_sources(response)

        return {
            "research_status": "completed",
            "research_result": result,
            "research_sources": sources,
            "messages": [
                AIMessage(content=result),
            ],
        }

    return {
        "research_status": response.status or "unknown",
        "messages": [
            AIMessage(
                content=(
                    "La investigación no ha finalizado correctamente. "
                    f"Estado: {response.status}."
                ),
            ),
        ],
    }


def route_research_start(
    state: PistaState,
) -> Literal["poll_research", "__end__"]:
    """Route according to the result of starting research."""
    last_message = state["messages"][-1]

    if isinstance(last_message, ToolMessage) and last_message.status == "success":
        return "poll_research"

    return "__end__"


def route_start(
    state: PistaState,
) -> Literal["chat", "poll_research"]:
    """Select the entry point for the current invocation."""
    if state.get("resume_research", False):
        return "poll_research"

    return "chat"


builder = StateGraph(PistaState)

builder.add_node("chat", chat_node)
builder.add_node(
    "tools",
    ToolNode(
        [find_educational_resource],
        handle_tool_errors=(ValueError,),
    ),
)
builder.add_node("start_research", start_research_node)
builder.add_node("poll_research", poll_research_node)

builder.add_conditional_edges(START, route_start)
builder.add_conditional_edges("chat", route_chat)
builder.add_edge("tools", "chat")
builder.add_conditional_edges("start_research", route_research_start)
builder.add_edge("poll_research", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)


def get_last_assistant_response(thread_id: str) -> str | None:
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    state = graph.get_state(config)

    for message in reversed(state.values.get("messages", [])):
        if isinstance(message, AIMessage):
            return message.text

    return None
