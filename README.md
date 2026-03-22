# 📈 Stonks AI

**Stonks AI** is a locally hosted, autonomous AI research assistant designed specifically for the Indian equity market (NSE/BSE). Powered by **CrewAI** and **Streamlit**, it orchestrates a team of specialized AI agents to deliver decisive _Entry, Hold, and Exit_ advice while keeping your data 100% private using local inference via **LM Studio**.

---

## 🌟 Key Features
- **Local Privacy**: Runs 100% locally via LM Studio. No API costs, no data shared with third-party cloud providers.
- **Multi-Agent Orchestration**: Utilizes a combination of four specialized agents:
    - 👔 **Orchestrator**: Evaluates user goals and synthesizes final verdicts.
    - 📈 **Chartist**: Conducts technical analysis (MACD, RSI, EMA, Bollinger Bands).
    - 🕵️ **Scout**: Gathers real-time news and market intelligence.
    - 📊 **Fundamentalist**: Analyzes financial health, DCF, and valuation margins.
- **Cross-Session Memory**: Remembers your designated investment profile (Horizon & Risk Appetite) using RAG over local ChromaDB/SQLite.
- **Glassmorphic UI**: Beautiful, dark-mode Streamlit multi-session chat interface.
- **Real-Time Web Scraping**: Integrates `crawl4ai` to scrape news and corporate events directly into Markdown.
- **Free Market Data**: Integrates `yfinance` & `pandas-ta` to grab quantitative and fundamental metrics at zero cost.

---

## 🛠 Prerequisites

1. **Python 3.10 – 3.13** installed on your system.
2. [UV](https://docs.astral.sh/uv/) dependency manager installed.
    ```bash
    pip install uv
    ```
3. **LM Studio** installed locally to serve LLM and Embedding endpoints.
    - Load a core Chat model (e.g. `qwen/qwen3-8b`).
    - Load an Embedding model (e.g. `nomic-ai/nomic-embed-text-v1.5`).
    - Start the Local Server in LM Studio (usually on `http://127.0.0.1:1234`).

---

## 🚀 Installation & Setup

1. **Clone the repository and install dependencies**:
    ```bash
    uv sync
    ```

2. **Configure Environment Variables**:
    Create a `.env` file in the root of the project with the following configuration:
    ```env
    # LM Studio Local API server
    OPENAI_API_BASE=http://127.0.0.1:1234/v1
    
    # Required by LiteLLM to route through the 'openai' compatibility layer natively
    OPENAI_API_KEY=lm-studio
    
    # Core LLM used by agents
    OPENAI_MODEL=openai/qwen/qwen3-8b
    
    # Embedding model used by CrewAI Memory (ChromaDB)
    OPENAI_EMBEDDING_MODEL=text-embedding-nomic-embed-text-v1.5
    
    # Location for CrewAI cross-session memory SQLite/DB files
    CREWAI_STORAGE_DIR=./crewai_memory
    ```

3. **Run the Application**:
    Launch the interactive chat interface via Streamlit:
    ```bash
    uv run streamlit run src/stonks_ai/app.py
    ```

---

## 🎮 Usage 

1. **Profile Onboarding**: Let the Orchestrator know your `Investment Horizon` and `Risk Appetite` directly in the chat interface. Your profile is automatically embedded in long-term memory.
2. **Commands**: Analyze any valid NSE/BSE ticker using the chat interface. You can use explicit commands for precision:
    - `@full RELIANCE.NS` — Runs the complete 4-agent Crew sequence.
    - `@technicals TCS.NS` — Runs isolated technical analysis.
    - `@fundamentals HDFC.NS` — Retrieves isolated financial health data.
    - `@news INFY.NS` — Performs standalone recent news crawling.
3. **Natural Chat**: Freely converse with the Orchestrator for general market questions or to seek clarification on previous research.
4. **Context Controls**: Keep token context healthy by using the `Summarise` and `Flush` buttons in the sidebar when context gets too crowded.

---

## ⚠️ Disclaimer

Stonks AI is **not registered with SEBI** (Securities and Exchange Board of India). All research generated is AI-based and for informational purposes only. This is **not financial advice**. Past performance is not indicative of future results. Equity investments are subject to market risk. Please evaluate all scheme-related documents independently before investing.
