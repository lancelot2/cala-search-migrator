"""
langchain_agent_after.py
-------------------------
The same LangChain ReAct agent from langchain_agent_before.py,
migrated to use the Cala API instead of Tavily and DuckDuckGo.

Key changes vs the BEFORE file:
  - TavilySearchResults  → mcp__cala__knowledge_search  (NL questions)
  - DuckDuckGoSearchRun  → mcp__cala__entity_search      (entity lookups)
  - No TAVILY_API_KEY needed
  - Results are sourced, structured, and scoped to the business/finance domain

Cala MCP tools used:
  - mcp__cala__knowledge_search   : open NL question → sourced markdown answer
  - mcp__cala__entity_search      : entity name → list of matched entities with IDs
  - mcp__cala__knowledge_query    : structured attribute filter → entity list
  - mcp__cala__retrieve_entity    : entity ID → full profile
"""

import os
import json
from typing import Optional
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain_openai import ChatOpenAI
from langchain import hub

# ── Cala wrappers ─────────────────────────────────────────────────────────────
# In a real deployment these would call the Cala MCP server via its transport.
# Here we show the logical interface; swap the body for your actual MCP client call.

def cala_knowledge_search(query: str) -> str:
    """
    Wrapper around mcp__cala__knowledge_search.
    Best for open-ended NL questions about companies, markets, people, geopolitics.
    Returns a sourced markdown answer with linked entities.
    """
    # Replace this block with your MCP client invocation, e.g.:
    #   result = mcp_client.call("mcp__cala__knowledge_search", {"input": query})
    result = mcp__cala__knowledge_search(input=query)  # noqa: F821  # MCP injected at runtime
    # The result is a markdown string with source citations
    return result


def cala_entity_search(name: str) -> str:
    """
    Wrapper around mcp__cala__entity_search.
    Best for resolving a named entity (company, person, country…) to its Cala ID,
    then you can call mcp__cala__retrieve_entity for the full profile.
    Returns a JSON list of candidate entities with their IDs and types.
    """
    # Replace with your MCP client invocation:
    #   result = mcp_client.call("mcp__cala__entity_search", {"name": name})
    result = mcp__cala__entity_search(name=name)  # noqa: F821  # MCP injected at runtime
    return json.dumps(result, indent=2)


def cala_knowledge_query(filters: str) -> str:
    """
    Wrapper around mcp__cala__knowledge_query.
    Best for structured attribute-based queries, e.g.:
      "SaaS companies in France with Series B funding"
    Input: plain English describing the filter criteria.
    Returns a structured list of matching entities.
    """
    result = mcp__cala__knowledge_query(input=filters)  # noqa: F821  # MCP injected at runtime
    return json.dumps(result, indent=2)


# ── Tools ─────────────────────────────────────────────────────────────────────

tools = [
    Tool(
        name="cala_search",
        func=cala_knowledge_search,
        description=(
            "Search Cala's business knowledge graph for factual answers about companies, "
            "people, markets, funding rounds, geopolitical entities, financial metrics, "
            "and corporate events. Input: a plain English question. "
            "Use this instead of Tavily or DuckDuckGo for business/finance queries."
        ),
    ),
    Tool(
        name="cala_entity_lookup",
        func=cala_entity_search,
        description=(
            "Look up a specific named entity (company name, person name, country…) in Cala "
            "to get its unique ID and type. Input: the entity name as a string. "
            "Use this when you need a precise entity profile rather than a general answer."
        ),
    ),
    Tool(
        name="cala_structured_query",
        func=cala_knowledge_query,
        description=(
            "Query Cala with structured filters, e.g. 'FinTech startups in Germany with "
            "Series A funding in 2023'. Input: a descriptive filter string. "
            "Use this for screening or discovery tasks."
        ),
    ),
]

# ── LLM ───────────────────────────────────────────────────────────────────────
os.environ.setdefault("OPENAI_API_KEY", "sk-...")

llm = ChatOpenAI(model="gpt-4o", temperature=0)

# ── Agent ─────────────────────────────────────────────────────────────────────
prompt = hub.pull("hwchase17/react")

agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)

agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    max_iterations=5,
    handle_parsing_errors=True,
)

# ── Example queries (same as before) ─────────────────────────────────────────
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
