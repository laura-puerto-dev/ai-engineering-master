import os

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from openai import OpenAI
from openai.types.responses import ResponseInputParam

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


def chat_node(state: MessagesState) -> dict:
    messages: ResponseInputParam = []

    for message in state["messages"]:
        if isinstance(message, HumanMessage):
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

print("¡Hola! Soy Pista. Escribe 'exit' para salir.")
print("Usa '/thread <id>' para cambiar de conversación.")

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
        continue

    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    result = graph.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
    )

    assistant_response = result["messages"][-1].text

    print(f"\nPista: {assistant_response}")
