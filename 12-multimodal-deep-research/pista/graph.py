import os

from config import client
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from openai.types.responses import ResponseInputParam
from prompts import SYSTEM_PROMPT


def chat_node(state: MessagesState) -> dict:
    messages: ResponseInputParam = []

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

            messages.append({"role": "user", "content": content})
        elif isinstance(message, AIMessage):
            messages.append({"role": "assistant", "content": message.text})

    response = client.responses.create(
        model=os.environ["MULTIMODAL_MODEL_ID"],
        instructions=SYSTEM_PROMPT,
        input=messages,
        store=False,
    )

    return {"messages": [AIMessage(content=response.output_text)]}


builder = StateGraph(MessagesState)

builder.add_node("chat", chat_node)

builder.add_edge(START, "chat")
builder.add_edge("chat", END)

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)


def get_last_assistant_response(thread_id: str) -> str | None:
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    state = graph.get_state(config)

    for message in reversed(state.values.get("messages", [])):
        if isinstance(message, AIMessage):
            return message.text

    return None
