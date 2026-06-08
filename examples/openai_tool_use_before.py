"""
openai_tool_use_before.py
--------------------------
Example of an OpenAI chat completions agent that uses native tool use
(function calling) to perform web search via the Tavily HTTP API.

This file illustrates the BEFORE state targeted by the Cala Search Migrator skill.
It shows the complete tool-use loop:
  1. Send messages + tool definitions to the model
  2. Detect a tool call in the response
  3. Execute the tool (HTTP call to Tavily)
  4. Send the tool result back to the model
  5. Get the final answer

The tool definition named "web_search" is the pattern this skill detects as
replaceable by mcp__cala__knowledge_search.
"""

import os
import json
import requests
from openai import OpenAI

# ── API keys ──────────────────────────────────────────────────────────────────
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "sk-...")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "tvly-...")

client = OpenAI(api_key=OPENAI_API_KEY)

# ── Tool definition ───────────────────────────────────────────────────────────
# This "web_search" function definition is what the skill detects as a search pattern.
tools = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web for up-to-date information. "
                "Use for questions about companies, people, markets, or recent events."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query in plain English.",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return. Default: 5.",
                        "default": 5,
                    },
                },
                "required": ["query"],
            },
        },
    }
]


# ── Tool implementation ───────────────────────────────────────────────────────

def web_search(query: str, max_results: int = 5) -> dict:
    """Call the Tavily Search API and return structured results."""
    response = requests.post(
        "https://api.tavily.com/search",
        headers={"Content-Type": "application/json"},
        json={
            "api_key": TAVILY_API_KEY,
            "query": query,
            "max_results": max_results,
            "search_depth": "advanced",
            "include_answer": True,
        },
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()

    # Summarise for the model: top answer + snippets
    return {
        "answer": data.get("answer", ""),
        "results": [
            {"title": r["title"], "url": r["url"], "content": r["content"][:300]}
            for r in data.get("results", [])[:max_results]
        ],
    }


# ── Tool dispatch ─────────────────────────────────────────────────────────────

TOOL_REGISTRY = {
    "web_search": web_search,
}


def execute_tool_call(tool_call) -> str:
    """Parse and execute a tool call returned by the model."""
    name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)

    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"Unknown tool: {name}"})

    result = TOOL_REGISTRY[name](**args)
    return json.dumps(result)


# ── Agent loop ────────────────────────────────────────────────────────────────

def run_agent(user_query: str) -> str:
    """
    Run the tool-use loop until the model produces a final answer.
    Supports multi-step tool calls (the model can call web_search multiple times).
    """
    messages = [
        {
            "role": "system",
            "content": (
                "You are a research assistant. Use the web_search tool to find "
                "accurate, up-to-date information before answering."
            ),
        },
        {"role": "user", "content": user_query},
    ]

    while True:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )

        choice = response.choices[0]

        # No tool call → model is done, return the final answer
        if choice.finish_reason == "stop":
            return choice.message.content

        # Tool call(s) requested
        if choice.finish_reason == "tool_calls":
            # Append the assistant's message (with tool_calls) to history
            messages.append(choice.message)

            # Execute each tool call and append results
            for tool_call in choice.message.tool_calls:
                tool_result = execute_tool_call(tool_call)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_result,
                    }
                )
            # Loop back → send tool results to the model


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    questions = [
        "What are the most recent layoffs in the tech industry?",
        "Give me a summary of OpenAI's latest product announcements.",
        "Which European country attracted the most VC investment in 2024?",
    ]

    for q in questions:
        print(f"\n{'='*60}")
        print(f"Query: {q}")
        print("="*60)
        answer = run_agent(q)
        print(f"Answer: {answer}")
