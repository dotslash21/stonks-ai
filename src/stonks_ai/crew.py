"""
StonksAi CrewAI crew definition.
Orchestrates four agents: Orchestrator, Chartist, Scout, Fundamentalist.
Connects to LM Studio at http://192.168.1.8:1234/v1 using qwen/qwen3-8b.
"""

from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List

from stonks_ai.tools.market_tools import MarketDataTool, FundamentalsTool
from stonks_ai.tools.technical_tool import TechnicalAnalysisTool
from stonks_ai.tools.crawl_tool import CrawlPageTool, NewsSearchTool

from stonks_ai.config import (
    LLM_MODEL,
    LLM_API_BASE,
    LLM_API_KEY,
    LLM_EMBEDDING_MODEL,
)


# ── LM Studio LLM (local) ─────────────────────────────────────────────────────
_lm_studio_llm = LLM(
    model=LLM_MODEL,
    base_url=LLM_API_BASE,
    api_key=LLM_API_KEY,  # LM Studio ignores key but LiteLLM requires one
    temperature=0.3,
    max_tokens=4096,
)


@CrewBase
class StonksAi:
    """StonksAi multi-agent research crew for Indian equity markets."""

    agents: List[BaseAgent]
    tasks: List[Task]

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    # ── Agents ────────────────────────────────────────────────────────────────

    @agent
    def orchestrator(self) -> Agent:
        return Agent(
            config=self.agents_config["orchestrator"],  # type: ignore[index]
            llm=_lm_studio_llm,
            verbose=True,
            memory=True,
        )

    @agent
    def chartist(self) -> Agent:
        return Agent(
            config=self.agents_config["chartist"],  # type: ignore[index]
            llm=_lm_studio_llm,
            tools=[TechnicalAnalysisTool(), MarketDataTool()],
            verbose=True,
            memory=True,  # Isolated context — no history bleed
        )

    @agent
    def scout(self) -> Agent:
        return Agent(
            config=self.agents_config["scout"],  # type: ignore[index]
            llm=_lm_studio_llm,
            tools=[NewsSearchTool(), CrawlPageTool()],
            verbose=True,
            memory=True,
        )

    @agent
    def fundamentalist(self) -> Agent:
        return Agent(
            config=self.agents_config["fundamentalist"],  # type: ignore[index]
            llm=_lm_studio_llm,
            tools=[FundamentalsTool(), MarketDataTool()],
            verbose=True,
            memory=True,
        )

    # ── Tasks ─────────────────────────────────────────────────────────────────

    @task
    def technical_analysis_task(self) -> Task:
        return Task(
            config=self.tasks_config["technical_analysis_task"],  # type: ignore[index]
        )

    @task
    def news_research_task(self) -> Task:
        return Task(
            config=self.tasks_config["news_research_task"],  # type: ignore[index]
        )

    @task
    def fundamental_analysis_task(self) -> Task:
        return Task(
            config=self.tasks_config["fundamental_analysis_task"],  # type: ignore[index]
        )

    @task
    def synthesis_task(self) -> Task:
        return Task(
            config=self.tasks_config["synthesis_task"],  # type: ignore[index]
            context=[
                self.technical_analysis_task(),
                self.news_research_task(),
                self.fundamental_analysis_task(),
            ],
        )

    # ── Crew ──────────────────────────────────────────────────────────────────

    @crew
    def crew(self) -> Crew:
        """Full research crew with sequential task execution and memory."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            memory=True,  # Enable cross-session persistent memory (ChromaDB)
            verbose=True,
            # Use configured local embedding endpoint — no external keys required
            embedder={
                "provider": "openai",
                "config": {
                    "model_name": LLM_EMBEDDING_MODEL,
                    "api_key": LLM_API_KEY,
                    "api_base": LLM_API_BASE,
                },
            },
        )
