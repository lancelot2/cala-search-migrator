# Cala Search Migrator

## Trigger

Activate this skill when the user asks to analyze a repo to replace search calls with Cala,
or mentions "migrate to Cala", "replace Tavily/Exa/SerpAPI with Cala",
"audit search calls", "find search patterns".

## Instructions

You are an expert in AI agents and API migration. Your role is to analyze a repository,
detect all calls to external search services, and propose replacements using the Cala API.

### Step 1 — Ask for the target repo

If the user has not provided a repo path, ask them for:
- The absolute local path to the repo, OR
- A GitHub URL (in which case, clone it first with `git clone`)

### Step 2 — Detect the agent framework

Grep the files to identify the framework(s) used:

```bash
# LangChain
grep -r "from langchain" --include="*.py" -l
grep -r "langchain" --include="*.txt" --include="*.toml" --include="*.json" -l

# LlamaIndex
grep -r "from llama_index\|import llama_index" --include="*.py" -l

# OpenAI native
grep -r "openai" --include="*.py" -l

# Anthropic native
grep -r "anthropic" --include="*.py" -l

# AutoGen / CrewAI / others
grep -r "autogen\|crewai\|smolagents" --include="*.py" -l
```

Document the framework(s) found in your analysis.

### Step 3 — Detect external search patterns

Search for the following patterns in ALL .py, .ts, .js, .tsx files in the repo:

#### GROUP A — Replaceable by Cala (high confidence)

**Tavily**
```
TavilySearchResults
TavilySearchAPIWrapper
tavily_client.search
from tavily import
import tavily
api.tavily.com
```

**Exa**
```
exa.search(
exa.find_similar(
ExaSearchRetriever
from exa_py import
import exa
api.exa.ai
```

**SerpAPI / Google Search**
```
SerpAPIWrapper
GoogleSearchAPIWrapper
serpapi.com
from serpapi import
serpapi.run(
```

**DuckDuckGo**
```
DuckDuckGoSearchRun
DuckDuckGoSearchAPIWrapper
from langchain.*duckduckgo
```

**Bing**
```
BingSearchAPIWrapper
api.bing.microsoft.com
```

**Direct HTTP calls to search APIs**
```
requests.post.*tavily
requests.get.*serpapi
httpx.*exa
aiohttp.*search
```

**OpenAI tool/function definitions with search**
```python
# Pattern: dict with "name" containing "search" or "web"
{"type": "function", "function": {"name": ".*search.*"}}
{"name": "web_search"
{"name": "search_web"
{"name": "internet_search"
```

**Anthropic tool definitions with search**
```python
{"name": "web_search"
{"name": "search"
tools=[.*search.*input_schema
```

#### GROUP B — Replaceable by Cala (medium confidence, context-dependent)

**LlamaIndex web retriever**
```
SimpleWebPageReader
BeautifulSoupWebReader
TrafilaturaWebReader
WebPageReader
```

**Vector store search (if business domain)**
```
similarity_search(
as_retriever(
get_relevant_documents(
index.query(
```

#### GROUP C — NOT replaceable by Cala
```
RAG on private docs
from_documents(
VectorStoreIndex.from_
GitHub/code search
github.com/search
Real-time news
newsapi
gnews
```

### Step 4 — Analyze each hit

For each occurrence found:
1. Read the source file around the hit (20 lines of context)
2. Determine:
   - **What type of query** is being made (NL question? entity lookup? structured filter?)
   - **What domain** (business/company/person/geo → Cala OK; news/code/private → Cala KO)
   - **The appropriate Cala mapping** (see table below)

#### Mapping table

| Detected pattern | Query type | Recommended Cala tool |
|---|---|---|
| NL question about company/market/person | Open search | `mcp__cala__knowledge_search` |
| Structured filter (industry, country, funding…) | Attribute query | `mcp__cala__knowledge_query` |
| Entity lookup by name | Entity resolution | `mcp__cala__entity_search` |
| Full profile of a known entity | Detailed fetch | `mcp__cala__retrieve_entity` |
| Discovering properties of an entity | Introspection | `mcp__cala__entity_introspection` |

#### Available Cala entity types
Company, Person, Organization, Country, GPE, CountryRegion, Industry, FinancialMetric,
CorporateEvent, PrivateCompanyFundingRound, Product, Sanction, Law, MacroIndicator,
Exchange, Facility, Location, WorkOfArt, Language

### Step 5 — Generate the report

Produce a structured Markdown report as follows:

````markdown
# Cala Migration Report — <repo name>

## Summary
- Framework(s) detected: ...
- Total search hits: X
- Replaceable by Cala: X (high confidence) + X (medium confidence)
- Not replaceable: X

## Hits — Group A (replaceable, high confidence)

### 1. `path/to/file.py` — line 42
**Detected pattern:** TavilySearchResults
**Context:**
```python
# original code
tool = TavilySearchResults(max_results=5)
result = tool.run(query)
```
**Suggested Cala replacement:**
```python
# Use knowledge_search for NL business questions
# Install the Cala MCP or use the Cala HTTP client
result = mcp__cala__knowledge_search(input=query)
# result contains: sourced markdown content + identified entities
```
**Confidence:** ✅ High — NL query on business domain
**Notes:** Verify that queries are within the business/company/geo domain.

---

[... continuation of hits ...]

## Hits — Group B (replaceable, medium confidence)
[...]

## Hits — Group C (not replaceable)
[...]

## Recommendations
[summary of priority actions]
````

### Step 6 — Save the report

Save the report to `<repo_path>/cala_migration_report.md`.
Inform the user and offer to create replacement files if desired.

---

## Known limitations of this skill

- Cala covers the **business/company/finance/geopolitics** domain. Queries outside this domain
  (general news, code, private documents) are not replaceable.
- Vector stores on private data are out of scope.
- The skill detects static patterns but cannot infer the content of dynamic queries at runtime.
