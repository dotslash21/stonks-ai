"""
Stonks AI — Streamlit multi-session chat interface.
Run with: streamlit run src/stonks_ai/app.py
"""

import sys
import time
from pathlib import Path

import streamlit as st

from stonks_ai.config import LLM_MODEL, LLM_API_BASE, LLM_API_KEY
from stonks_ai.db import (
    add_message,
    clear_context,
    create_session,
    delete_session,
    get_messages,
    get_sessions,
    init_db,
    replace_messages,
)

# ── Path setup ────────────────────────────────────────────────────────────────
SRC_ROOT = Path(__file__).parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Stonks AI — Indian Market Research",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Dark gradient background */
.stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #0d1527 50%, #0a1020 100%);
    color: #e2e8f0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d1b2a 0%, #112240 100%);
    border-right: 1px solid #1e3a5f;
}

/* Session buttons */
.session-btn {
    width: 100%;
    text-align: left;
    background: rgba(30, 58, 95, 0.4);
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    padding: 10px 14px;
    color: #a0c4ff;
    font-size: 0.88rem;
    cursor: pointer;
    transition: all 0.2s ease;
    margin-bottom: 4px;
}
.session-btn:hover { background: rgba(30, 58, 95, 0.8); border-color: #4a90d9; }
.session-btn.active { background: rgba(74, 144, 217, 0.25); border-color: #4a90d9; color: #e2e8f0; }

/* Token meter */
.token-label { font-size: 0.75rem; color: #64748b; margin-bottom: 2px; }

/* Chat messages */
.stChatMessage {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 12px !important;
    margin-bottom: 8px !important;
}

/* Assistant message */
.stChatMessage[data-testid="chat-message-assistant"] {
    background: rgba(74, 144, 217, 0.08) !important;
    border-color: rgba(74, 144, 217, 0.2) !important;
}

/* Command pills */
.cmd-pill {
    display: inline-block;
    background: rgba(74, 144, 217, 0.15);
    border: 1px solid #4a90d9;
    border-radius: 20px;
    padding: 2px 12px;
    font-size: 0.78rem;
    color: #7db8f7;
    margin: 2px;
}

/* Verdict badges */
.verdict-entry  { color: #4ade80; font-weight: 700; }
.verdict-hold   { color: #facc15; font-weight: 700; }
.verdict-exit   { color: #f87171; font-weight: 700; }

/* Glass card */
.glass-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 20px 24px;
    margin-bottom: 16px;
}

/* Header */
.app-header {
    background: linear-gradient(90deg, #1a3a6c 0%, #0d2550 100%);
    border-radius: 16px;
    padding: 20px 28px;
    margin-bottom: 24px;
    border: 1px solid #2a4a7f;
}
.app-header h1 { margin: 0; font-size: 1.8rem; color: #e2e8f0; }
.app-header p  { margin: 4px 0 0; color: #94a3b8; font-size: 0.9rem; }

/* Disclaimer */
.disclaimer {
    font-size: 0.72rem;
    color: #475569;
    border-top: 1px solid #1e3a5f;
    padding-top: 12px;
    margin-top: 24px;
    line-height: 1.5;
}

/* Hide Streamlit branding */
#MainMenu, footer, header { visibility: hidden; }

/* Chat input */
.stChatInput > div {
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid #2a4a7f !important;
    border-radius: 12px !important;
}

/* Buttons */
.stButton > button {
    border-radius: 8px;
    border: 1px solid #2a4a7f;
    background: rgba(74, 144, 217, 0.12);
    color: #a0c4ff;
    font-size: 0.82rem;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    background: rgba(74, 144, 217, 0.3);
    border-color: #4a90d9;
    color: #fff;
}
</style>
""",
    unsafe_allow_html=True,
)

# ── Constants ─────────────────────────────────────────────────────────────────
MAX_TOKENS = 8000  # context window cap for meter (qwen3-8b ~32k, we keep buffer)
TOOL_COMMANDS = {
    "@technicals": "technical_analysis",
    "@news": "news_research",
    "@fundamentals": "fundamental_analysis",
    "@full": "full_analysis",
    "/technicals": "technical_analysis",
    "/news": "news_research",
    "/fundamentals": "fundamental_analysis",
    "/full": "full_analysis",
}


# ── Helpers ───────────────────────────────────────────────────────────────────


def estimate_tokens(messages: list[dict]) -> int:
    """Rough token estimate: chars / 4."""
    total = sum(len(m.get("content", "")) for m in messages)
    return total // 4


def detect_command(text: str) -> tuple[str | None, str | None]:
    """Returns (command_type, ticker) if user input starts with a command."""
    text = text.strip()
    for cmd, cmd_type in TOOL_COMMANDS.items():
        if text.lower().startswith(cmd):
            remainder = text[len(cmd) :].strip()
            # Extract ticker: first WORD after command, e.g. "@technicals RELIANCE.NS"
            parts = remainder.split()
            ticker = parts[0].upper() if parts else None
            return cmd_type, ticker
    return None, None


def build_crew_inputs(
    ticker: str,
    period: str = "1y",
) -> dict:
    return {
        "ticker": ticker,
        "period": period,
    }


def run_single_tool(tool_name: str, ticker: str) -> str:
    """Run a single specialist tool directly (bypasses full crew)."""
    if tool_name == "technical_analysis":
        from stonks_ai.tools.technical_tool import TechnicalAnalysisTool

        return TechnicalAnalysisTool()._run(ticker=ticker, period="1y")
    elif tool_name == "news_research":
        from stonks_ai.tools.crawl_tool import NewsSearchTool

        return NewsSearchTool()._run(query=f"{ticker} latest news India")
    elif tool_name == "fundamental_analysis":
        from stonks_ai.tools.market_tools import FundamentalsTool

        return FundamentalsTool()._run(ticker=ticker)
    return f"Unknown tool: {tool_name}"


def run_full_analysis(ticker: str) -> str:
    """Kick off the full CrewAI 4-agent pipeline."""
    from stonks_ai.crew import StonksAi

    inputs = build_crew_inputs(ticker)
    result = StonksAi().crew().kickoff(inputs=inputs)
    return result.raw


def summarise_context(messages: list[dict], session_id: int) -> str:
    """Ask the LLM to summarize the conversation and replace history."""
    from crewai import LLM

    llm = LLM(
        model=LLM_MODEL,
        base_url=LLM_API_BASE,
        api_key=LLM_API_KEY,
        temperature=0.2,
        max_tokens=1024,
    )
    history_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)
    prompt = (
        "Please create a concise summary (under 300 words) of the following investment research "
        "conversation. Preserve key tickers mentioned, verdicts given, and user preferences stated.\n\n"
        + history_text
    )
    summary = llm.call([{"role": "user", "content": prompt}])

    condensed = [{"role": "system", "content": f"[Summarised context]\n{summary}"}]
    replace_messages(session_id, condensed)
    return summary


# ── Init DB ───────────────────────────────────────────────────────────────────
init_db()

# ── Session state defaults ────────────────────────────────────────────────────
if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = None
if "discovery_done" not in st.session_state:
    st.session_state.discovery_done = False

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📈 Stonks AI")
    st.markdown("*Indian Market Research*")
    st.divider()

    # ── New chat ──────────────────────────────────────────────────────────────
    if st.button("＋ New Chat", use_container_width=True):
        new_id = create_session(f"Chat {int(time.time())}")
        st.session_state.active_session_id = new_id
        st.session_state.discovery_done = False
        st.rerun()

    st.markdown("#### Sessions")

    sessions = get_sessions()
    for s in sessions:
        col1, col2 = st.columns([5, 1])
        is_active = s["id"] == st.session_state.active_session_id
        btn_label = f"{'▶ ' if is_active else ''}{s['name']}"
        with col1:
            if st.button(btn_label, key=f"sess_{s['id']}", use_container_width=True):
                st.session_state.active_session_id = s["id"]
                st.rerun()
        with col2:
            if st.button("🗑", key=f"del_{s['id']}"):
                delete_session(s["id"])
                if st.session_state.active_session_id == s["id"]:
                    st.session_state.active_session_id = None
                st.rerun()

    st.divider()

    # ── Token meter ───────────────────────────────────────────────────────────
    if st.session_state.active_session_id:
        msgs = get_messages(st.session_state.active_session_id)
        tokens_used = estimate_tokens(msgs)
        pct = min(tokens_used / MAX_TOKENS, 1.0)
        meter_color = "normal" if pct < 0.6 else "inverse"
        st.markdown(
            f'<div class="token-label">Context Window: {tokens_used:,} / {MAX_TOKENS:,} tokens</div>',
            unsafe_allow_html=True,
        )
        st.progress(pct)

        # ── Context controls ──────────────────────────────────────────────────
        st.markdown("#### Context Controls")
        col_s, col_f = st.columns(2)
        with col_s:
            if st.button("🔃 Summarise", use_container_width=True):
                with st.spinner("Summarising..."):
                    summary = summarise_context(
                        msgs, st.session_state.active_session_id
                    )
                st.success("Context condensed!")
                st.rerun()
        with col_f:
            if st.button("🗑 Flush", use_container_width=True):
                clear_context(st.session_state.active_session_id)
                st.success("Context cleared.")
                st.rerun()

    st.divider()

    # ── Command reference ─────────────────────────────────────────────────────
    st.markdown("#### Commands")
    for cmd in ["@technicals", "@news", "@fundamentals", "@full"]:
        st.markdown(
            f'<span class="cmd-pill">{cmd} TICKER.NS</span>',
            unsafe_allow_html=True,
        )

# ── MAIN AREA ─────────────────────────────────────────────────────────────────
st.markdown(
    """
<div class="app-header">
  <h1>📈 Stonks AI</h1>
  <p>Autonomous multi-agent research for Indian equity markets (NSE/BSE) · Read-Only · Powered by Local LLM</p>
</div>
""",
    unsafe_allow_html=True,
)

if not sessions and st.session_state.active_session_id is None:
    # Welcome state
    st.markdown(
        """
    <div class="glass-card">
        <h3 style="margin-top:0; color:#7db8f7;">Welcome to Stonks AI 👋</h3>
        <p>Your private, local AI assistant for Indian equity research. No data leaves your machine.</p>
        <ul>
            <li>Tell me about your <b>Investment Horizon</b> and <b>Risk Appetite</b> in the chat so I remember them</li>
            <li>Click <b>＋ New Chat</b> to start a session</li>
            <li>Use commands like <code>@full RELIANCE.NS</code> for a complete analysis</li>
        </ul>
    </div>
    """,
        unsafe_allow_html=True,
    )
    st.stop()

if st.session_state.active_session_id is None:
    st.info("Select or create a chat session from the sidebar.")
    st.stop()

# ── Discovery Gate ─────────────────────────────────────────────────────────────
session_id = st.session_state.active_session_id
messages = get_messages(session_id)

if not messages and not st.session_state.discovery_done:
    st.markdown(
        """
    <div class="glass-card">
        <h3 style="margin-top:0; color:#7db8f7;">🎯 Quick Setup</h3>
        <p>Tell me about your investment profile, or just start chatting/running analysis.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📊 Analyse a stock now", use_container_width=True):
            st.session_state.discovery_done = True
            st.rerun()
    with col2:
        if st.button("💬 Just chat", use_container_width=True):
            st.session_state.discovery_done = True
            st.rerun()
    st.stop()

# ── Render chat history ───────────────────────────────────────────────────────
for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ── Chat input ────────────────────────────────────────────────────────────────
placeholder = (
    "Ask anything · Try: @full RELIANCE.NS · @technicals TCS.NS · @news HDFC.NS"
)
user_input = st.chat_input(placeholder)

if user_input:
    # Persist and show user message
    add_message(session_id, "user", user_input)
    with st.chat_message("user"):
        st.markdown(user_input)

    # ── Command routing ───────────────────────────────────────────────────────
    cmd_type, ticker = detect_command(user_input)

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        log_expander = st.expander("🔍 Agent Logs", expanded=False)

        if cmd_type and ticker:
            with response_placeholder.container():
                with st.spinner(f"🤖 Running **{cmd_type}** on **{ticker}**..."):
                    try:
                        if cmd_type == "full_analysis":
                            with log_expander:
                                st.info(
                                    f"Spawning 4 agents: Orchestrator · Chartist · Scout · Fundamentalist\n"
                                    f"Ticker: {ticker} | Consulting user memory profile..."
                                )
                            response = run_full_analysis(ticker)
                        else:
                            with log_expander:
                                st.info(
                                    f"Running isolated {cmd_type} tool for {ticker}"
                                )
                            response = run_single_tool(cmd_type, ticker)
                    except Exception as e:
                        response = f"⚠️ Error running analysis: {e}"

        elif cmd_type and not ticker:
            response = f"⚠️ Please provide a ticker symbol after the command. E.g. `{user_input.split()[0]} RELIANCE.NS`"
        else:
            # General chat — route to orchestrator agent directly
            with st.spinner("🤔 Thinking..."):
                try:
                    from crewai import LLM, Agent

                    llm = LLM(
                        model=LLM_MODEL,
                        base_url=LLM_API_BASE,
                        api_key=LLM_API_KEY,
                        temperature=0.4,
                        max_tokens=2048,
                    )
                    # Build context from current session history
                    history = get_messages(session_id)
                    history_text = "\n".join(
                        f"{m['role'].upper()}: {m['content']}"
                        for m in history[:-1]  # exclude latest
                    )
                    full_prompt = (
                        (f"Conversation so far:\n{history_text}\n\nUSER: {user_input}")
                        if history_text
                        else f"USER: {user_input}"
                    )

                    orchestrator = Agent(
                        role="Lead Market Research Orchestrator",
                        goal="Answer the user's Indian market research question clearly and concisely.",
                        backstory=(
                            "You are a seasoned Indian equity strategist. You provide factual, "
                            "nuanced market commentary. You are strictly read-only and always add a "
                            "SEBI disclaimer when giving specific investment views."
                        ),
                        llm=llm,
                        verbose=False,
                        memory=True,
                    )
                    result = orchestrator.kickoff(full_prompt)
                    response = result.raw
                except Exception as e:
                    host = LLM_API_BASE.replace("/v1", "")
                    response = f"⚠️ LLM connection error: {e}\n\nEnsure local LLM is running at `{host}`."

        response_placeholder.markdown(response)

    # Persist assistant response
    add_message(session_id, "assistant", response)

# ── Disclaimer footer ─────────────────────────────────────────────────────────
st.markdown(
    """
<div class="disclaimer">
    ⚠️ <b>Disclaimer:</b> Stonks AI is not registered with SEBI (Securities and Exchange Board of India).
    All research is AI-generated and for informational purposes only. This is <b>not financial advice</b>.
    Past performance is not indicative of future results. Equity investments are subject to market risk.
    Please read all scheme-related documents carefully before investing.
</div>
""",
    unsafe_allow_html=True,
)
