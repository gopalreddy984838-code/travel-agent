import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

TAVILY_API_KEY = "tvly-437vzn-y95Onrk1yfFlodyuNGSUKGPO0VHN3hogHMQaIcO7Hs"
AVIATION_STACK_API_KEY = "4dc2dcb4b56984a410bb5b6a8360397c"
OPENWEATHER_API_KEY = "6b8112248929ce535f7bedfd2f0c683c"
DATABASE_URL = os.getenv("DATABASE_URL")

def get_llm():
    

    return ChatOpenAI(
        model=os.getenv("AI_CREDITS_MODEL", "gpt-4o-mini"),
        api_key="sk-live-02da77c6fceb37b8e9460942344fa49ea2ae788bd3713d3fa9652489770b6f2a",
        base_url=os.getenv(
            "AI_CREDITS_BASE_URL",
            "https://api.aicredits.in/v1"
        ),
        temperature=0
    )
