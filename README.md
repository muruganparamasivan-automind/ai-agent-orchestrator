# AI Agent Orchestrator

> Multi-agent AI system where a Planner Agent decomposes complex tasks and delegates to specialist sub-agents (Coder, Analyst, Writer, Researcher) — with memory, reflection, and a Streamlit UI.

[![CI](https://github.com/muruganparamasivan-automind/ai-agent-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/muruganparamasivan-automind/ai-agent-orchestrator/actions)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![Claude](https://img.shields.io/badge/powered%20by-Claude%20API-orange)](https://anthropic.com)
[![Redis](https://img.shields.io/badge/memory-Redis-red)](https://redis.io)
[![Docker](https://img.shields.io/badge/docker-compose-blue)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## How it works

```
User Task: "Build a Python scraper AND write a blog post about web scraping best practices"
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│                    PLANNER AGENT                        │
│  Analyzes task → Creates execution plan with task DAG   │
└──────┬─────────────┬──────────────┬────────────────────┘
       │             │              │
       ▼             ▼              ▼
  ┌─────────┐  ┌──────────┐  ┌──────────┐
  │  CODER  │  │ ANALYST  │  │  WRITER  │   ← Run in dependency order
  │  Agent  │  │  Agent   │  │  Agent   │
  └────┬────┘  └────┬─────┘  └────┬─────┘
       │             │              │
       └─────────────┴──────────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │   REFLECTION AGENT   │   ← Quality check
         └───────────┬───────────┘
                     │
                     ▼
         ┌───────────────────────┐
         │   PLANNER SYNTHESIS  │   ← Final cohesive answer
         └───────────────────────┘
                     │
              ┌──────┴──────┐
              ▼             ▼
           Redis          SQLite
        (session)       (long-term)
```

---

## Specialist Agents

| Agent | Speciality | Best for |
|---|---|---|
| **Planner** | Task decomposition & synthesis | Automatic — always runs |
| **Coder** | Software engineering | Code, scripts, debugging, APIs |
| **Analyst** | Data & business intelligence | Analysis, research, comparisons |
| **Writer** | Professional content creation | Reports, emails, documentation |
| **Researcher** | Information synthesis | Topic research, best practices |

---

## Quickstart

### 1. Install

```bash
git clone https://github.com/muruganparamasivan-automind/ai-agent-orchestrator.git
cd ai-agent-orchestrator
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Add your ANTHROPIC_API_KEY
```

### 2. Run CLI

```bash
# Simple task
python main.py "Write a Python function to parse JSON with error handling and tests"

# Multi-agent task (uses coder + writer)
python main.py "Build a FastAPI auth system and document the API endpoints"

# Research + analysis task
python main.py "Compare LangChain vs LlamaIndex for enterprise RAG" --session research-session

# Save output
python main.py "Create a data pipeline design for real-time analytics" --output design.md
```

### 3. Launch Streamlit UI

```bash
streamlit run src/ui/streamlit_app.py
```

Open `http://localhost:8501` — full agent visualization with plan, outputs, and reflection.

### 4. Start with Docker (includes Redis)

```bash
docker-compose up -d
```

API available at `http://localhost:8002`

---

## Example outputs

**Task:** *"Analyze the tradeoffs of microservices vs monolith, and write an executive summary"*

```
EXECUTION PLAN
─────────────────────────────
Strategy: Parallel research + analysis, then write executive summary

[t1] RESEARCHER: Research microservices architecture patterns, benefits and tradeoffs
[t2] ANALYST:    Analyze business tradeoffs, cost, and organizational impact  (depends on: t1)
[t3] WRITER:     Write executive summary for C-suite audience                (depends on: t1, t2)

AGENT EXECUTION
─────────────────────────────
t1 (researcher) — 8.2s, 892 tokens
t2 (analyst)    — 6.4s, 743 tokens
t3 (writer)     — 5.1s, 621 tokens

REFLECTION
─────────────────────────────
Quality: 94% | Completeness: 97%

FINAL ANSWER
═════════════════════════════
## Executive Summary: Microservices vs Monolith Architecture

**Recommendation:** For teams under 50 engineers, start with a well-structured monolith...
[continues with full executive summary]
```

---

## Memory system

The orchestrator remembers past sessions:

```python
from src.agents.orchestrator import Orchestrator

# Session 1 — teach it something
orch = Orchestrator(session_id="project-alpha")
orch.run("Our tech stack is FastAPI + PostgreSQL + Redis")

# Session 2 — it remembers
orch2 = Orchestrator(session_id="project-alpha")
result = orch2.run("Write deployment docs for our tech stack")
# Automatically uses remembered context ↑
```

Memory layers:
- **Redis** — Fast session cache (last 20 interactions, 1hr TTL)
- **SQLite** — Persistent long-term storage (all sessions)

---

## API

```bash
# Async run (for long tasks)
curl -X POST http://localhost:8002/run \
  -H "Content-Type: application/json" \
  -d '{"task": "Build a REST API design for an e-commerce platform", "session_id": "my-session"}'
# → {"job_id": "abc-123", "session_id": "...", "status": "running"}

# Poll for result
curl http://localhost:8002/run/abc-123

# Session history
curl http://localhost:8002/sessions/my-session/history
```

Full OpenAPI docs: `http://localhost:8002/docs`

---

## Project structure

```
ai-agent-orchestrator/
├── main.py                        # CLI entry point
├── src/
│   ├── agents/
│   │   ├── orchestrator.py        # Main orchestration pipeline
│   │   ├── planner.py             # Task planner & synthesizer
│   │   └── specialists.py        # Coder, Analyst, Writer, Researcher
│   ├── memory/
│   │   └── memory_manager.py     # Redis + SQLite dual-layer memory
│   ├── api/
│   │   └── app.py                # FastAPI backend
│   └── ui/
│       └── streamlit_app.py      # Streamlit visualization UI
├── tests/
├── docker-compose.yml             # Redis + API stack
├── Dockerfile
└── .env.example
```

---

## Roadmap

- [ ] LangGraph state machine integration for complex DAG flows
- [ ] Streaming token output to UI
- [ ] Web search tool for researcher agent
- [ ] Code execution sandbox for coder agent
- [ ] Agent performance benchmarking dashboard
- [ ] Multi-model support (GPT-4o, Gemini as fallback)

---

## Author

Built by [Murugan Paramasivan](https://github.com/muruganparamasivan-automind) — AI/Agentic AI Solution Leader

---

## License

MIT License
