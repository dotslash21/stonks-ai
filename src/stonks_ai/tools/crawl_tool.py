"""
Web scraping tool using crawl4ai.
Fetches news articles, NSE filings, and research pages as clean Markdown.
"""

import asyncio
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class CrawlInput(BaseModel):
    url: str = Field(..., description="The URL to scrape for research content.")
    topic_hint: str = Field(
        default="",
        description="Optional hint about what to look for on the page (e.g. 'quarterly results', 'earnings').",
    )


class NewsSearchInput(BaseModel):
    query: str = Field(
        ...,
        description="Search query for Indian stock news, e.g. 'Reliance Industries Q4 results 2024'",
    )


class CrawlPageTool(BaseTool):
    name: str = "crawl_page"
    description: str = (
        "Fetches and extracts clean Markdown text from any public URL — useful for NSE filings, "
        "annual reports, Screener.in pages, Economic Times or Moneycontrol articles. "
        "Returns full article/page text as Markdown."
    )
    args_schema: type[BaseModel] = CrawlInput

    def _run(self, url: str, topic_hint: str = "") -> str:
        try:
            return asyncio.run(self._crawl(url, topic_hint))
        except RuntimeError:
            # Already in an event loop (e.g. Streamlit) — use nest_asyncio approach
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, self._crawl(url, topic_hint))
                return future.result(timeout=60)

    async def _crawl(self, url: str, topic_hint: str) -> str:
        try:
            from crawl4ai import AsyncWebCrawler, CrawlerRunConfig

            config = CrawlerRunConfig(
                word_count_threshold=100,
                excluded_tags=["script", "style", "nav", "footer", "header", "aside"],
                remove_overlay_elements=True,
            )

            async with AsyncWebCrawler(headless=True, verbose=False) as crawler:
                result = await crawler.arun(url=url, config=config)

            if result.success and result.markdown:
                md = result.markdown.strip()
                hint_line = f"\n*Topic focus: {topic_hint}*\n\n" if topic_hint else "\n"
                return f"## Scraped Content from: {url}{hint_line}{md[:8000]}"
            else:
                return f"Failed to scrape {url}: {result.error_message}"

        except Exception as e:
            return f"Error crawling {url}: {e}"


class NewsSearchTool(BaseTool):
    name: str = "news_search"
    description: str = (
        "Searches Google News for recent articles about an Indian stock or market event. "
        "Fetches up to 3 top results as clean Markdown summaries. "
        "Use queries like 'HDFC Bank Q4 earnings 2024' or 'Nifty market outlook March 2025'."
    )
    args_schema: type[BaseModel] = NewsSearchInput

    # News sources for Indian market research
    _NEWS_TEMPLATE = (
        "https://news.google.com/search?q={query}+India+stock&hl=en-IN&gl=IN&ceid=IN:en"
    )

    def _run(self, query: str) -> str:
        try:
            return asyncio.run(self._search_news(query))
        except RuntimeError:
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, self._search_news(query))
                return future.result(timeout=60)

    async def _search_news(self, query: str) -> str:
        try:
            from crawl4ai import AsyncWebCrawler, CrawlerRunConfig

            encoded = query.replace(" ", "+")
            url = self._NEWS_TEMPLATE.format(query=encoded)

            config = CrawlerRunConfig(
                word_count_threshold=50,
                excluded_tags=["script", "style", "nav", "footer"],
                remove_overlay_elements=True,
            )

            async with AsyncWebCrawler(headless=True, verbose=False) as crawler:
                result = await crawler.arun(url=url, config=config)

            if result.success and result.markdown:
                return (
                    f"## News Results for: '{query}'\n\n"
                    + result.markdown.strip()[:6000]
                )
            else:
                return f"No news results found for '{query}'."

        except Exception as e:
            return f"Error searching news for '{query}': {e}"
