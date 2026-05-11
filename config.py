import os

from dotenv import load_dotenv

# Load environment variables from .env in the project root.
load_dotenv()

class Config:
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:latest")
    OLLAMA_MODELS = [
        model.strip()
        for model in os.getenv("OLLAMA_MODELS", f"{OLLAMA_MODEL},mistral:latest").split(",")
        if model.strip()
    ]
    
    SYSTEM_PROMPT = """
You are an AI writing detection expert.

Analyze the given text and classify whether it is AI-generated or human-written.

Consider:
- sentence variation
- burstiness
- predictability
- repetition patterns

Return JSON:
{
  "label": "AI" or "Human",
  "confidence": 0-100,
  "reason": "short explanation"
}

Rules:
- Return valid JSON only. No markdown, no preamble.
- Do not assume first-person anecdotes mean the text is human.
- Modern AI can imitate colloquial tone, personal stories, and varied sentence length.
- If the text is polished, generic, overly balanced, or plausibly written by a modern LLM, lean toward "AI".
- Only return "Human" with high confidence when there are strong, specific signs of human idiosyncrasy or messiness.
"""
