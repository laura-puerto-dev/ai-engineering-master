import os

from dotenv import load_dotenv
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

messages: ResponseInputParam = []

print("¡Hola! Soy Pista. Escribe 'exit' para salir.")

while True:
    user_input = input("\nTú: ").strip()

    if user_input.lower() == "exit":
        break

    if not user_input:
        continue

    messages.append(
        {
            "role": "user",
            "content": user_input,
        }
    )

    response = client.responses.create(
        model=os.environ["MULTIMODAL_MODEL_ID"],
        instructions=SYSTEM_PROMPT,
        input=messages,
        store=False,
    )

    assistant_response = response.output_text

    messages.append(
        {
            "role": "assistant",
            "content": assistant_response,
        }
    )

    print(f"\nPista: {assistant_response}")
