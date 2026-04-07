import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Initialize the client with NVIDIA's base URL
client = OpenAI(
  base_url="https://integrate.api.nvidia.com/v1",
  api_key=os.environ.get("NVIDIA_TRUCK_KEY")
)

# Call a model (e.g., Llama-3 or Mistral)
completion = client.chat.completions.create(
  model="meta/llama-3.1-405b-instruct",
  messages=[{"role":"user","content":"How do I optimize GPU memory in Python?"}],
  temperature=0.2,
  top_p=0.7,
  max_tokens=1024,
  stream=True
)

for chunk in completion:
  if chunk.choices and chunk.choices[0].delta.content is not None:
    print(chunk.choices[0].delta.content, end="")

print()  # Final newline after streaming