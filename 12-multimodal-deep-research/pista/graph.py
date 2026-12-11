from config import chat_model
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from prompts import SYSTEM_PROMPT
from tools import find_educational_resource

chat_model_with_tools = chat_model.bind_tools([find_educational_resource])


def chat_node(state: MessagesState) -> dict:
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


builder = StateGraph(MessagesState)

builder.add_node("chat", chat_node)
builder.add_node(
    "tools",
    ToolNode(
        [find_educational_resource],
        handle_tool_errors=(ValueError,),
    ),
)

builder.add_edge(START, "chat")
builder.add_conditional_edges("chat", tools_condition)
builder.add_edge("tools", "chat")

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)


def get_last_assistant_response(thread_id: str) -> str | None:
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    state = graph.get_state(config)

    for message in reversed(state.values.get("messages", [])):
        if isinstance(message, AIMessage):
            return message.text

    return None
