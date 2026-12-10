import os

from config import client
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from openai.types.responses import ResponseInputParam
from prompts import SYSTEM_PROMPT


def chat_node(state: MessagesState) -> dict:
    messages: ResponseInputParam = []

    for message in state["messages"]:
        if isinstance(message, HumanMessage):
            image_text = message.additional_kwargs.get("image_text")

            if image_text:
                content = (
                    f"{message.text}\n\n"
                    f"[Content extracted from the attached image]\n"
                    f"{image_text}"
                )

                messages.append({"role": "user", "content": content})
            else:
                messages.append({"role": "user", "content": message.text})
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
