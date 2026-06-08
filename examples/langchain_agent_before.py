"""
langchain_agent_before.py
--------------------------
Example of a LangChain ReAct agent that uses external search tools:
  - TavilySearchResults  (web search, requires TAVILY_API_KEY)
  - DuckDuckGoSearchRun  (fallback, no API key needed)

This file illustrates the BEFORE state targeted by the Cala Search Migrator skill.
Compare with langchain_agent_after.py to see the Cala migration.
"""

import os
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_openai import ChatOpenAI
from langchain import hub

# ── API keys ──────────────────────────────────────────────────────────────────
os.environ.setdefault("OPENAI_API_KEY", "sk-...")
os.environ.setdefault("TAVILY_API_KEY", "tvly-...")

# ── Search tools ──────────────────────────────────────────────────────────────

# PRIMARY: Tavily — paid web search API optimized for LLM agents
tavily_tool = TavilySearchResults(
    max_results=5,
    search_depth="advanced",       # "basic" or "advanced"
    include_answer=True,           # ask Tavily to synthesize an answer
    include_raw_content=False,
)

# FALLBACK: DuckDuckGo — free, no auth, less reliable
ddg_tool = DuckDuckGoSearchRun()

tools = [
    Tool(
        name="web_search",
        func=tavily_tool.run,
        description=(
            "Search the web for up-to-date information about companies, people, "
            "markets, or any factual question. Input: a plain English query string."
        ),
    ),
    Tool(
        name="fallback_search",
        func=ddg_tool.run,
        description=(
            "Fallback web search via DuckDuckGo when the primary search is unavailable. "
            "Input: a plain English query string."
        ),
    ),
]

# ── LLM ───────────────────────────────────────────────────────────────────────
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# ── Agent ─────────────────────────────────────────────────────────────────────
# Pull the standard ReAct prompt from LangChain Hub
prompt = hub.pull("hwchase17/react")

agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)

agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    max_iterations=5,
    handle_parsing_errors=True,
)

# ── Example queries ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    questions = [
        "What is the latest funding round of Mistral AI?",
        "Who are the main competitors of Stripe in the payment processing space?",
        "Which country has the highest GDP growth rate in Southeast Asia in 2024?",
    ]

    for q in questions:
        print(f"\n{'='*60}")
        print(f"Query: {q}")
        print("="*60)
        result = agent_executor.invoke({"input": q})
        print(f"Answer: {result['output']}")
