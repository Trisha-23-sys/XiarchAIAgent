import os

from dotenv import load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient


load_dotenv()


@tool
def web_search(query: str) -> str:
    """
    Search the web for current and relevant information.
    Returns concise, source-focused results for the AI agent.
    """

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        return "TAVILY_API_KEY is not configured."

    try:
        client = TavilyClient(api_key=api_key)

        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=5
        )

        results = response.get("results", [])

        if not results:
            return "No search results found."

        formatted_results = []

        for index, result in enumerate(results, start=1):

            title = result.get("title", "").strip()
            content = result.get("content", "").strip()
            url = result.get("url", "").strip()

            # Keep individual search results concise
            if len(content) > 1200:
                content = content[:1200] + "..."

            formatted_results.append(
                f"""
SOURCE {index}

Title:
{title}

Summary:
{content}

URL:
{url}
"""
            )

        return "\n".join(formatted_results)

    except Exception as e:
        return f"Search failed: {str(e)}"