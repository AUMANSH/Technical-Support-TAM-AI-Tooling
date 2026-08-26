from google import genai
from src.config import GEMINI_API_KEY

# We use gemini-2.5-pro for complex reasoning (triage, eval)
# and gemini-2.5-flash for faster summarization if needed.
# For deterministic output, we will configure temperature=0.0 where requested.

client = genai.Client(api_key=GEMINI_API_KEY)
