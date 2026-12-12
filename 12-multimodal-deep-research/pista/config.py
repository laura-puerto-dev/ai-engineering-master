import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from openai import OpenAI

load_dotenv()

client = OpenAI()

chat_model = ChatOpenAI(
    model=os.environ["MULTIMODAL_MODEL_ID"],
    use_responses_api=True,
    store=False,
)
