"""
Configuration settings for Stonks AI.
Loads settings from the .env file.
"""

import os
from dotenv import load_dotenv

# Load variables from .env into os.environ
load_dotenv()

# Common configurations
LLM_MODEL: str = os.environ.get("OPENAI_MODEL", "openai/qwen/qwen3-8b")
LLM_API_BASE: str = os.environ.get("OPENAI_API_BASE", "http://127.0.0.1:1234/v1")
LLM_API_KEY: str = os.environ.get("OPENAI_API_KEY")

# CrewAI specific memory configuration
LLM_EMBEDDING_MODEL: str = os.environ.get(
    "OPENAI_EMBEDDING_MODEL", "text-embedding-nomic-embed-text-v1.5"
)
