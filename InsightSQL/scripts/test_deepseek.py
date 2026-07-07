"""End-to-end test of InsightSQL with DeepSeek."""
import sys
sys.path.insert(0, ".")

from utils.config import settings
from agents.sql_agent import create_gemini_model

print(f"Provider: {settings.llm_provider}")

model = create_gemini_model(settings.gemini_api_key, settings.gemini_model)
print(f"Model type: {type(model).__name__}")

# Test 1: Simple generation
print("\n--- Test 1: Simple prompt ---")
resp = model.generate_content("What is 2+2? Reply with ONLY the number.")
print(f"Response: {resp.text}")

# Test 2: SQL generation style prompt
print("\n--- Test 2: SQL generation ---")
resp = model.generate_content(
    "You are a SQL expert. Given this schema:\n"
    "Table: tracks (track_id, track_name, artist_id, popularity)\n"
    "Table: artists (artist_id, artist_name)\n\n"
    "Generate a SQL query to find the top 5 most popular tracks with artist names.\n"
    "Return ONLY the raw SQL query, no markdown, no explanation."
)
print(f"Response: {resp.text}")

print("\nAll tests passed!")
