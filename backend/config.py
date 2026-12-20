import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATION_STACK_API_KEY")
OPENWEATHER_API_KEY =  os.getenv("OPENWEATHER_API_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")

def get_llm():
    

    return ChatOpenAI(
        model=os.getenv("AI_CREDITS_MODEL", "gpt-4o-mini"),
        api_key=os.getenv("AI_CREDITS_API_KEY"),
        base_url=os.getenv(
            "AI_CREDITS_BASE_URL",
            "https://api.aicredits.in/v1"
        ),
        temperature=0
    )
