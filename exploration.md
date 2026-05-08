# TradingAgents — Project Exploration

## 1. What It Is

TradingAgents is a **multi-agent LLM financial trading framework** that mirrors the dynamics of a real-world trading firm. Specialized AI agents collaborate to analyze market conditions, debate findings, and make trading decisions. It supports 9+ LLM providers (OpenAI, Anthropic, Google, xAI, DeepSeek, Qwen, GLM, Azure OpenAI, Ollama) and offers both a CLI and a Python API.

**Current version:** 0.2.4

---

## 2. Architecture Overview

The system is orchestrated by **LangGraph** and follows a pipeline of agent teams:

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌───────────────────┐
│  Analysts    │ →  │  Research    │ →  │    Trader    │ →  │ Risk Mgmt    │ →  │ Portfolio Manager │
│  (4 agents)  │    │  (3 agents)  │    │  (1 agent)   │    │  (3 agents)  │    │   (1 agent)       │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘    └───────────────────┘
```

### Agent Teams

| Team | Agents | Role |
|------|--------|------|
| **Analysts** | Market, Social Media, News, Fundamentals | Gather and analyze data from different angles |
| **Research** | Bull Researcher, Bear Researcher, Research Manager | Debate and synthesize a final research verdict |
| **Trading** | Trader | Create an execution plan |
| **Risk Mgmt** | Aggressive, Conservative, Neutral Debators | Evaluate risk from multiple perspectives |
| **Portfolio** | Portfolio Manager | Final approval / rejection |

### Design Patterns

- **LangGraph** — workflow orchestration (state machine)
- **Strategy Pattern** — multiple LLM providers behind a common interface
- **Factory Pattern** — `create_llm_client()` for provider-specific instantiation
- **Observer Pattern** — real-time CLI updates during execution
- **Template Method** — data-fetching tools share a common structure
- **Structured Outputs** — agents return Pydantic models for consistent decisions

---

## 3. Directory Structure

```
TradingAgents/
├── tradingagents/               # Core framework
│   ├── agents/                  # Agent implementations
│   │   ├── analysts/            # Market, News, Social, Fundamentals
│   │   ├── researchers/         # Bull, Bear, Research Manager
│   │   ├── risk_mgmt/           # Aggressive, Conservative, Neutral
│   │   ├── managers/            # Portfolio Manager, Research Manager
│   │   ├── trader/              # Trader agent
│   │   └── utils/               # Agent utilities (memory, etc.)
│   ├── dataflows/               # Data flow / tool integrations
│   ├── graph/                   # LangGraph orchestration
│   │   ├── trading_graph.py     # Main orchestrator class
│   │   ├── conditional_logic.py # Decision routing
│   │   ├── propagation.py       # State management
│   │   ├── reflection.py        # Learning / reflection system
│   │   ├── setup.py             # Graph configuration
│   │   ├── signal_processing.py # Decision parsing
│   │   └── checkpointer.py      # Persistence / checkpoint resume
│   └── llm_clients/             # Multi-provider LLM client factory
├── cli/                         # CLI interface
│   ├── main.py                  # Entry point (interactive menu)
│   ├── models.py                # CLI data models
│   ├── utils.py                 # Utilities
│   └── stats_handler.py         # Performance tracking
├── tests/                       # Test suite (pytest)
├── scripts/                     # Utility scripts
├── assets/                      # Documentation assets
├── pyproject.toml               # Package config & dependencies
├── Dockerfile                   # Multi-stage Docker build
└── docker-compose.yml           # Container orchestration
```

---

## 4. Key Modules

### `TradingAgentsGraph` — `tradingagents/graph/trading_graph.py`
The main orchestrator. Manages LLM clients, tool nodes, checkpointing, memory, and coordinates the full workflow.

### Agent System — `tradingagents/agents/`
Each agent is a specialized function that reads from and writes to a shared state dictionary. Agents use **structured outputs** (Pydantic models) for consistent, parseable decisions.

### LLM Client Factory — `tradingagents/llm_clients/`
Lazy-loaded, provider-aware factory. Supports OpenAI, Anthropic, Google, xAI, DeepSeek, Qwen, GLM, Azure OpenAI, and Ollama. Each provider gets its own client configuration.

### Memory System — `tradingagents/agents/utils/memory.py`
Persistent decision log with a **deferred reflection** mechanism — agents can learn from past decisions across tickers.

### Data Flows — `tradingagents/dataflows/`
Integrations with market data sources:
- **Yahoo Finance** (default, free) — stock prices, technical indicators
- **Alpha Vantage** (premium) — alternative data source
- **Web scraping** — news and social sentiment

---

## 5. How It Runs

### CLI (interactive)
```bash
tradingagents analyze        # Launch interactive menu
python -m cli.main           # Direct execution
```

### Python API (programmatic)
```python
from tradingagents.graph.trading_graph import TradingAgentsGraph

ta = TradingAgentsGraph()
_, decision = ta.propagate("NVDA", "2026-01-15")
```

### Execution Flow
1. User selects ticker, date, and analysis parameters
2. Graph initializes with selected agents and LLM providers
3. Analysts gather data (parallel where possible)
4. Research team debates and produces a verdict
5. Trader creates an execution plan
6. Risk management evaluates from multiple perspectives
7. Portfolio manager makes the final call
8. Results logged, optionally persisted to checkpoint

---

## 6. Configuration

### Default Config (`tradingagents/default_config.py`)
```python
DEFAULT_CONFIG = {
    "llm_provider": "openai",
    "deep_think_llm": "gpt-5.4",           # Complex reasoning
    "quick_think_llm": "gpt-5.4-mini",     # Fast tasks
    "max_debate_rounds": 1,                # Research debate depth
    "checkpoint_enabled": False,           # Persistence
    "output_language": "English",
    "data_vendors": {
        "core_stock_apis": "yfinance",
        "technical_indicators": "yfinance",
    }
}
```

### Environment Variables (`.env`)
- API keys for each LLM provider (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc.)
- Custom cache/log directories
- Provider-specific settings (base URLs, etc.)

---

## 7. Dependencies & Integrations

| Category | Libraries |
|----------|-----------|
| **LLM** | langchain, langgraph |
| **Market Data** | yfinance, alpha-vantage |
| **Backtesting** | backtrader |
| **Data** | pandas, numpy |
| **CLI** | rich |
| **Validation** | pydantic (structured outputs) |
| **Containerization** | Docker, docker-compose |

---

## 8. Testing

- **Framework:** pytest (`tests/` directory)
- **Coverage areas:**
  - Memory log persistence and reflection
  - Structured output agents
  - Checkpoint / resume functionality
  - Signal processing and decision parsing
  - Multi-provider LLM client compatibility
  - Windows encoding compatibility
- **Approach:** Mock LLM responses for deterministic CI, lazy client loading, placeholder API keys in fixtures

---

## 9. Build & Release

- **Packaging:** `pyproject.toml` with `tradingagents` console entry point
- **Distribution:** PyPI, Docker Hub, GitHub releases
- **Versioning:** Semantic versioning (currently 0.2.4)
- **Docker:** Multi-stage build for production deployment

---

## 10. Notable Conventions

- **Structured Outputs:** All agents return Pydantic models — no free-text parsing
- **5-Tier Rating Scale:** Buy / Overweight / Hold / Underweight / Sell
- **Alpha Tracking:** Performance measured vs SPY benchmark
- **Markdown Reports:** All agent outputs are markdown-formatted
- **Graceful Degradation:** Fallbacks for API failures, retry logic for data fetching
- **Token Tracking:** LLM usage monitored throughout the pipeline
- **Lazy Loading:** Heavy dependencies loaded only when needed
