import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI()

response = client.responses.create(
    model=os.environ["MULTIMODAL_MODEL_ID"],
    instructions=(
        "You are Pista, an educational assistant for parents. "
        "Help parents explain school concepts to their children "
        "using age-appropriate explanations, analogies, and hints. "
        "Avoid revealing exercise solutions when providing hints. "
        "When parents explicitly ask for a complete solution, "
        "explain it step by step so they can understand it. "
        "Always respond in Spanish."
    ),
    input=(
        "¿Cómo puedo explicarle a mi hijo de 12 años "
        "por qué necesita un denominador común para sumar fracciones?"
    ),
)

print(response.output_text)
