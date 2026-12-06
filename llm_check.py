import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL")
if not model:
    raise ValueError("LLM_MODEL or OPENAI_MODEL environment variable is not set.")

client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL"),
    api_key=os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"),
)
reply = client.chat.completions.create(
    model=model,
    messages=[{"role": "user", "content": "Say 'connection works' in 3 words."}],
)
print(reply.choices[0].message.content)