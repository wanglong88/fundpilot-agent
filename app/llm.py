import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

# 创建智谱客户端
client = OpenAI(
    api_key=os.getenv("MODEL_API_KEY"),
    base_url=os.getenv("MODEL_BASE_URL")
)

def call_model(messages: list[dict]) -> str:
    # TODO：调用大模型 API
  
    completion = client.chat.completions.create(
        model="glm-5.3-flash",
        messages=messages,
        top_p=0.7,
        temperature=0.9
    )
    
    response = completion.choices[0].message.content
    return response
    
    
