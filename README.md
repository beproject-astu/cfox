# CFOX — Multi-Agent Explainable Finance Decision Intelligence

**An Explainable Multi-Agent AI Framework for Financial Decision Intelligence and Scenario Simulation for Indian MSMEs**

CFOX is an AI-powered Financial Decision Intelligence platform (Virtual CFO) for Indian MSMEs. It goes beyond bookkeeping and reporting by combining a verified Financial Analytics Engine, ML forecasting, anomaly detection, scenario simulation, multi-agent orchestration, and explainable AI to answer forward-looking questions like *"Can we afford to hire three employees this quarter?"* — with evidence-backed, human-reviewed recommendations.

> **Core principle:** The LLM never performs financial calculations. All numbers come from verified computation (Financial Analytics Engine, ML models, Scenario Engine); the LLM only explains already-computed, evidence-backed results.

## Team

B.E. Major Project — Team 4, Department of Computer Engineering, Thadomal Shahani Engineering College (TSEC), Mumbai — AY 2026–2027
Guide: Prof. Vaibhav Ambhire
Members: Udit Ahuja, Tejashwini Gowda, Ayushi Negi, Shivendra Patil

## Repo Structure

```
backend/            FastAPI backend (APIs for analytics, forecast, anomalies, scenarios, agents, RAG)
frontend/           React dashboard
analytics_engine/   Core Financial Analytics Engine (Python) — KPIs, ratios, cash flow
agents/             Multi-agent layer (Orchestrator, Analytics, Forecasting, Anomaly, Scenario, RAG agents)
data/               Synthetic/anonymized MSME datasets, test data (see .gitignore — raw data not committed)
```

## Documentation

- [`CLAUDE.md`](./CLAUDE.md) — condensed architectural rules for AI-assisted development in this repo
- [`CFOX_Project_Context.md`](./CFOX_Project_Context.md) — full project context: problem statement, architecture, modules, scope, evaluation plan

## Status

🚧 Early stage — architecture and requirements defined, implementation in progress (see Development Strategy in project context, Phase 1 onward).

## Tech Stack (proposed)

Frontend: React · Backend: FastAPI · DB: PostgreSQL · Vector DB: ChromaDB/FAISS · Agent framework: LangGraph/CrewAI (TBD) · ML: Python, Pandas, Prophet/XGBoost, Isolation Forest
