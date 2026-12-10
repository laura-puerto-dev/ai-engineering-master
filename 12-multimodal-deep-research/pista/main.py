import base64
import mimetypes
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from openai import OpenAI
from openai.types.responses import (
    ResponseInputImageParam,
    ResponseInputParam,
)

load_dotenv()

client = OpenAI()

SYSTEM_PROMPT = (
    "You are Pista, an educational assistant for parents. "
    "Help parents explain school concepts to their children "
    "using age-appropriate explanations, analogies, and hints. "
    "Avoid revealing exercise solutions when providing hints. "
    "When parents explicitly ask for a complete solution, "
    "explain it step by step so they can understand it. "
    "Always respond in Spanish."
)


def encode_image(image_path: Path) -> str:
    return base64.b64encode(image_path.read_bytes()).decode("utf-8")


def build_image_content(image_path: Path) -> ResponseInputImageParam:
    mime_type, _ = mimetypes.guess_type(image_path.name)

    if mime_type not in {"image/png", "image/jpeg", "image/webp", "image/gif"}:
        raise ValueError(f"Unsupported image format: {image_path.suffix}")

    encoded_image = encode_image(image_path)

    return {
        "type": "input_image",
        "image_url": f"data:{mime_type};base64,{encoded_image}",
        "detail": "auto",
    }


def extract_image_text(image_path: Path) -> str:
    response = client.responses.create(
        model=os.environ["MULTIMODAL_MODEL_ID"],
        instructions=(
            "Extract the educational content from the image. "
            "Preserve all relevant text, numbers, mathematical "
            "expressions, diagrams, and visual information. "
            "Do not solve the exercises or provide explanations. "
            "Do not invent missing or unreadable information. "
            "Respond in Spanish."
        ),
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "Extract the content of this image.",
                    },
                    build_image_content(image_path),
                ],
            }
        ],
        store=False,
    )

    return response.output_text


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

thread_id = "pista-001"
pending_image: Path | None = None

print("¡Hola! Soy Pista. Escribe 'exit' para salir.")
print("Usa '/thread <id>' para cambiar de conversación.")
print("Usa '/image <path>' para adjuntar una imagen.")

while True:
    user_input = input(f"\n[{thread_id}] Tú: ").strip()

    if user_input.lower() == "exit":
        break

    if not user_input:
        continue

    if user_input == "/thread" or user_input.startswith("/thread "):
        new_thread_id = user_input[len("/thread") :].strip()

        if not new_thread_id:
            print("Uso: /thread <id>")
            continue

        thread_id = new_thread_id
        print(f"Conversación activa: {thread_id}")

        pending_image = None
        continue

    if user_input == "/image" or user_input.startswith("/image "):
        image_path = Path(user_input[len("/image") :].strip())

        if not image_path.is_file():
            print("Error: el archivo no existe o no es válido.")
            continue

        pending_image = image_path
        print(f"Imagen adjuntada: {pending_image.name}")
        continue

    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    if pending_image is not None:
        image_text = extract_image_text(pending_image)

        message = HumanMessage(
            content=user_input,
            additional_kwargs={
                "image_path": str(pending_image),
                "image_text": image_text,
            },
        )
    else:
        message = HumanMessage(content=user_input)

    result = graph.invoke(
        {"messages": [message]},
        config=config,
    )

    pending_image = None

    assistant_response = result["messages"][-1].text

    print(f"\nPista: {assistant_response}")
