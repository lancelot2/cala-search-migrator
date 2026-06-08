# Cala Search Migrator — Claude Code Skill

![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-blue?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![Python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat-square)

A Claude Code skill that audits AI agent repositories, detects all external search service calls,
and generates a migration plan to replace them with the [Cala API](https://cala.ai). Supports
LangChain, LlamaIndex, OpenAI tool use, Anthropic tool use, and raw HTTP calls.

---

## What it does

The skill executes a 6-step workflow automatically:

1. **Identify the target repo** — accepts a local path or a GitHub URL (auto-clones if remote)
2. **Detect the agent framework** — identifies LangChain, LlamaIndex, OpenAI, Anthropic, AutoGen, CrewAI, smolagents
3. **Scan for external search patterns** — greps all `.py`, `.ts`, `.js`, `.tsx` files for known search service signatures
4. **Analyze each hit** — reads surrounding context, classifies the query type, and determines domain fit
5. **Generate a structured report** — Markdown report with per-hit analysis, confidence level, and ready-to-use Cala replacement code
6. **Save the report** — writes `cala_migration_report.md` to the repo root and offers to generate replacement files

---

## Supported patterns

The skill detects calls to the following services:

| Service | Patterns detected |
|---|---|
| **Tavily** | `TavilySearchResults`, `TavilySearchAPIWrapper`, `tavily_client.search`, `from tavily import` |
| **Exa** | `exa.search()`, `exa.find_similar()`, `ExaSearchRetriever`, `from exa_py import` |
| **SerpAPI / Google** | `SerpAPIWrapper`, `GoogleSearchAPIWrapper`, `from serpapi import`, `serpapi.run()` |
| **DuckDuckGo** | `DuckDuckGoSearchRun`, `DuckDuckGoSearchAPIWrapper` |
| **Bing** | `BingSearchAPIWrapper`, `api.bing.microsoft.com` |
| **HTTP direct calls** | `requests.post.*tavily`, `httpx.*exa`, `aiohttp.*search` |
| **OpenAI tool definitions** | Function dicts with names matching `search`, `web_search`, `internet_search` |
| **Anthropic tool definitions** | Tool dicts with names matching `search`, `web_search` |
| **LlamaIndex web readers** | `SimpleWebPageReader`, `BeautifulSoupWebReader`, `TrafilaturaWebReader` |

---

## Cala API mapping

| Query type | Recommended Cala tool |
|---|---|
| Open NL question about company/market/person | `mcp__cala__knowledge_search` |
| Structured filter (industry, country, funding stage…) | `mcp__cala__knowledge_query` |
| Entity lookup by name | `mcp__cala__entity_search` |
| Full profile of a known entity | `mcp__cala__retrieve_entity` |
| Discovering an entity's available properties | `mcp__cala__entity_introspection` |

---

## Usage

In a Claude Code session, trigger the skill by typing:

```
/cala-search-migrator
```

Or describe the task in natural language:

```
Analyze this repo and migrate all search calls to Cala: /path/to/my-agent-repo
```

```
Audit https://github.com/myorg/my-agent and replace Tavily with Cala
```

Claude will walk through the 6-step workflow automatically and produce a
`cala_migration_report.md` in the target repo.

---

## Cala entity types

Cala's knowledge graph covers the following entity types:

`Company` · `Person` · `Organization` · `Country` · `GPE` · `CountryRegion` · `Industry` ·
`FinancialMetric` · `CorporateEvent` · `PrivateCompanyFundingRound` · `Product` · `Sanction` ·
`Law` · `MacroIndicator` · `Exchange` · `Facility` · `Location` · `WorkOfArt` · `Language`

---

## Limitations

- **Domain coverage:** Cala specializes in business, finance, company intelligence, and geopolitics.
  Queries about general news, code repositories, or private/internal documents are **not** replaceable.
- **Private vector stores:** RAG pipelines built on proprietary document collections are out of scope.
- **Dynamic queries:** The skill detects static code patterns. It cannot evaluate what queries will
  look like at runtime if they are built dynamically from user input.
- **Confidence levels:** Group B hits (vector store search, LlamaIndex web readers) require manual
  review to confirm the domain is a fit for Cala.

---

## Examples

See the [`examples/`](examples/) directory for:

- [`langchain_agent_before.py`](examples/langchain_agent_before.py) — LangChain agent using Tavily + DuckDuckGo
- [`langchain_agent_after.py`](examples/langchain_agent_after.py) — Same agent migrated to Cala
- [`openai_tool_use_before.py`](examples/openai_tool_use_before.py) — OpenAI tool-use agent with Tavily HTTP call

---

## License

MIT — see [LICENSE](LICENSE).

---

> Built for [Claude Code](https://claude.ai/code) · Powered by [Cala](https://cala.ai)
