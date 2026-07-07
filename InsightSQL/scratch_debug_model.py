import sys
sys.path.append(r"C:\Users\HP PC\Documents\sql\InsightSQL")

from utils.config import settings
from agents.sql_agent import create_gemini_model

print("LLM Provider:", settings.llm_provider)
print("DeepSeek API Key:", settings.deepseek_api_key)
print("DeepSeek API URL:", settings.deepseek_api_url)
print("DeepSeek Model:", settings.deepseek_model)

model = create_gemini_model(settings.gemini_api_key, settings.gemini_model)
print("Model instance:", type(model))
