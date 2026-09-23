# CFOX — Multi-Agent Explainable Finance Decision Intelligence

> **Purpose of this document:** This file is a self-contained project context document intended to be given to another AI model so that it can understand the CFOX project without needing access to previous conversations, presentations, or documents.

---

## 1. Project Identity

### Official Project Title

**CFOX: Multi-Agent Explainable Finance Decision Intelligence**

### Expanded Project Description

**An Explainable Multi-Agent AI Framework for Financial Decision Intelligence and Scenario Simulation for Indian MSMEs**

### Project Positioning

CFOX is an **AI-powered Financial Decision Intelligence platform / Virtual CFO for Indian MSMEs**.

The central idea is **not** to build a chatbot that merely answers questions over financial documents. The core contribution is a computational financial intelligence pipeline that:

1. ingests and cleans financial data,
2. computes verified financial metrics,
3. forecasts future financial outcomes,
4. detects anomalous transactions,
5. performs what-if scenario simulation,
6. coordinates specialized AI agents,
7. produces evidence-backed recommendations,
8. explains those recommendations in natural language, and
9. keeps the human decision-maker in control.

The LLM is therefore an **explanation and interaction layer**, not the source of financial calculations.

---

## 2. Academic / Team Information

- **Institution:** Thadomal Shahani Engineering College (TSEC), Mumbai
- **Department:** Department of Computer Engineering
- **Project Type:** B.E. Major Project
- **Academic Year:** 2026–2027
- **Team Number:** 4
- **Guide / Mentor:** Prof. Vaibhav Ambhire

### Team Members

1. Udit Ahuja
2. Tejashwini Gowda
3. Ayushi Negi
4. Shivendra Patil

---

## 3. Domain

Primary domains:

- Artificial Intelligence
- Machine Learning
- Multi-Agent AI / Agentic AI
- Financial Technology (FinTech)
- Predictive Analytics
- Financial Analytics
- Explainable AI (XAI)
- Retrieval-Augmented Generation (RAG)
- Scenario Simulation
- Decision Intelligence

A proposal document also discusses **Financial Knowledge Graphs** as a possible architectural component. However, the more concrete approved architecture emphasizes the verified Financial Analytics Engine, ML models, scenario simulation, Decision Engine, evidence layer, RAG, and LLM explanation. A Financial Knowledge Graph should therefore be treated as an architectural enhancement / proposed component unless explicitly included in the implementation plan.

---

# 4. Problem Background

Indian MSMEs commonly use accounting and bookkeeping platforms such as:

- TallyPrime
- Zoho Books
- QuickBooks
- Excel-based ledgers
- GST-related records
- Bank statements
- Invoices
- Payroll records

These systems are useful for recording transactions, generating reports, invoicing, payroll, and compliance-related activities.

However, the project identifies a gap between **recording what happened** and **helping the business decide what to do next**.

Typical strategic questions an MSME owner may need to answer include:

- Can the company afford to hire three more employees this quarter?
- How many months of cash runway remain?
- Which department is quietly overspending?
- What happens if the company purchases machinery worth ₹X?
- What is the financial effect of a 15% revenue decline?
- Should the company take a loan for expansion?
- How will a change in budget allocation affect profitability?
- Are there unusual or suspicious transactions that need review?

Traditional accounting software generally provides historical reports and bookkeeping functionality, while answering these forward-looking questions often requires manual spreadsheet analysis, financial expertise, or external consultants.

CFOX is designed to address this decision-support gap.

---

# 5. Core Problem Statement

**Traditional accounting and bookkeeping systems primarily focus on transaction recording, reporting, invoicing, payroll, and compliance support. They do not provide an integrated, explainable, predictive and scenario-based financial decision-support system specifically designed for the needs of Indian MSMEs.**

CFOX aims to transform raw and historical financial records into:

**Financial Data → Verified Analytics → Forecasts / Anomalies / Scenarios → Decision Intelligence → Evidence → Explainable Recommendation → Human Decision**

---

# 6. Research Motivation

The project is motivated by the convergence of several mature technologies:

- Large Language Models (LLMs)
- Multi-Agent AI
- Machine Learning
- Predictive Analytics
- Explainable AI
- Retrieval-Augmented Generation
- Financial analytics

The research direction is to combine these technologies into a single financial decision-intelligence pipeline rather than treating the LLM as the entire system.

The project presentation specifically distinguishes between:

### What existing bookkeeping tools answer

- What happened?
- What transactions occurred?
- What is the historical financial position?
- What invoices or payroll records exist?

### What decision intelligence should help answer

- What is likely to happen next?
- Why is a particular financial trend occurring?
- What risks should be investigated?
- What happens under a particular business scenario?
- What action could be considered?
- What evidence supports the recommendation?

---

# 7. Research Gap

The project identifies the following gaps in existing solutions.

| Existing approach | Capability | Identified limitation |
|---|---|---|
| TallyPrime / Zoho Books / QuickBooks | Bookkeeping, invoicing, reporting, GST/payroll support | Limited predictive and scenario-based decision guidance |
| Enterprise financial AI assistants | Conversational financial analysis | Often enterprise-oriented and not specifically designed around Indian MSME workflows and transaction-level explainability |
| Forecasting models | Revenue / expense / cash-flow prediction | Often implemented as isolated forecasting systems rather than an integrated decision pipeline |
| Generic RAG / LLM finance assistants | Natural-language Q&A over documents | Can hallucinate or produce unsupported figures when calculations are not grounded in verified computation |
| Standalone anomaly detection | Flags unusual transactions | Does not necessarily connect anomalies with forecasting, scenarios and explainable decisions |

### Research Gap Addressed by CFOX

CFOX aims to integrate:

**Financial Analytics + Forecasting + Anomaly Detection + Scenario Simulation + Multi-Agent Coordination + Evidence + Explainability + RAG**

into one human-in-the-loop financial decision-support architecture for Indian MSMEs.

---

# 8. What CFOX Is

CFOX can be understood as a **Virtual AI CFO / Financial Decision Intelligence System**.

It analyzes structured and semi-structured business-financial data and provides decision support through specialized analytical capabilities.

It is intended to help an MSME owner or finance team:

- understand current financial health,
- identify unusual transactions,
- forecast future financial conditions,
- simulate business decisions,
- retrieve relevant policies/regulations/documents,
- receive evidence-backed recommendations,
- understand why a recommendation was generated.

---

# 9. What CFOX Is NOT

This distinction is important.

### CFOX is not simply:

- a generic chatbot,
- a basic RAG application,
- a document question-answering system,
- an accounting/bookkeeping replacement,
- an autonomous financial decision-maker,
- an LLM that directly calculates financial figures.

### CFOX is primarily:

**A computational Financial Decision Intelligence system with a Multi-Agent AI and explainability layer.**

The LLM is one component, not the entire project.

---

# 10. Central Technical Principle

The most important architectural rule is:

> **The LLM must never be the source of financial calculations.**

The intended flow is:

**Financial Data → Data Cleaning → Financial Analytics Engine → ML Models / Scenario Engine → Decision Engine → Evidence Layer → RAG Knowledge Base where required → LLM Explanation → Dashboard**

Financial values should originate from verified computations.

The LLM should explain already-computed values and retrieved information rather than inventing numbers.

This separation is one of the main safeguards against hallucinated financial advice.

---

# 11. Target Users

Primary target:

- Indian MSME owners
- Small and medium-sized business finance teams
- Business managers involved in financial planning

Potential secondary users:

- Accountants / financial analysts working with MSMEs
- Management teams
- Consultants assisting MSMEs

The project is especially focused on organizations that may not have access to a full-time CFO or expensive financial consulting.

---

# 12. Indian MSME Differentiation

The project is designed around Indian SME workflows and data sources.

Potentially supported inputs include:

- Tally exports
- GST records / returns
- Excel ledgers
- Bank statements
- UPI-related transaction records
- Invoices
- Payroll data
- Budgets
- Company policies
- Vendor agreements

The Indian context is important because the system is not intended as a generic global financial chatbot.

---

# 13. Main System Architecture

## High-Level Pipeline

```text
                 ┌─────────────────────────────┐
                 │       Financial Data        │
                 │ Tally / GST / Excel / Bank  │
                 │ Invoices / Payroll / Budget │
                 └──────────────┬──────────────┘
                                │
                                ▼
                 ┌─────────────────────────────┐
                 │       Data Cleaning         │
                 │ Validation / Normalization  │
                 └──────────────┬──────────────┘
                                │
                                ▼
                 ┌─────────────────────────────┐
                 │ Financial Analytics Engine  │
                 │ KPIs / Ratios / Cash Flow   │
                 └──────────────┬──────────────┘
                                │
             ┌──────────────────┼──────────────────┐
             ▼                  ▼                  ▼
     ┌───────────────┐  ┌───────────────┐  ┌───────────────┐
     │  Forecasting  │  │    Anomaly    │  │   Scenario    │
     │     Engine    │  │   Detection   │  │  Simulation   │
     └───────┬───────┘  └───────┬───────┘  └───────┬───────┘
             │                  │                  │
             └──────────────────┼──────────────────┘
                                ▼
                 ┌─────────────────────────────┐
                 │        Decision Engine      │
                 │ Recommendation / Risk Logic │
                 └──────────────┬──────────────┘
                                │
                                ▼
                 ┌─────────────────────────────┐
                 │      Evidence Layer         │
                 │ Calculations + Transactions │
                 │ Confidence + Supporting Data│
                 └──────────────┬──────────────┘
                                │
                         ┌──────┴──────┐
                         │             │
                         ▼             ▼
                  ┌────────────┐ ┌────────────┐
                  │    RAG     │ │ Multi-Agent│
                  │ Knowledge  │ │ Orchestrator│
                  │   Base     │ └─────┬──────┘
                  └─────┬──────┘       │
                        │              │
                        └──────┬───────┘
                               ▼
                    ┌──────────────────────┐
                    │   LLM Explanation    │
                    │ Natural Language /   │
                    │ Evidence-Grounded QA │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Dashboard / Human    │
                    │ Decision Maker       │
                    └──────────────────────┘
```

---

# 14. Major Modules

## Module 1 — Data Ingestion and Data Cleaning

### Purpose

Convert heterogeneous financial data into a consistent internal representation.

### Possible input sources

- Tally exports
- Excel / CSV ledgers
- GST records
- Bank statements
- Invoices
- Payroll data
- Budgets

### Responsibilities

- File ingestion
- Schema validation
- Data type normalization
- Date normalization
- Duplicate checking
- Missing-value handling
- Category normalization
- Vendor normalization
- Department mapping
- Transaction validation

The exact ingestion formats and supported file schemas should be finalized during implementation.

---

# 15. Module 2 — Financial Analytics Engine

This is one of the **core original engineering components** of CFOX.

The engine should be implemented in Python and should calculate financial indicators directly from the ingested data.

### Core metrics

- Revenue
- Expenses
- Cash flow
- Burn rate
- Cash runway
- EBITDA
- Gross margin
- Net profit margin
- Liquidity ratios
- Profitability ratios
- Department-wise expenditure

### Why this module matters

The financial analytics engine provides the trusted numerical foundation for the rest of the system.

For example:

```text
Raw Transactions
      ↓
Financial Analytics Engine
      ↓
Verified Metrics
      ↓
Forecasting / Scenario / Decision Engine
      ↓
Recommendation
```

The LLM should not replace this engine.

---

# 16. Module 3 — Forecasting Engine

The forecasting engine predicts future financial conditions using historical financial data.

### Proposed model candidates

- Prophet
- XGBoost
- LSTM

The final model should be selected based on:

- dataset characteristics,
- availability of sufficient historical data,
- predictive performance,
- computational feasibility,
- interpretability,
- project timeline.

### Forecast targets

- Revenue
- Expenses
- Cash flow
- Future cash balance
- Potentially profitability

### Role in CFOX

Forecasts feed into:

- cash-flow planning,
- scenario simulation,
- risk identification,
- decision support.

---

# 17. Module 4 — Anomaly Detection Engine

The anomaly detection engine identifies unusual financial activity.

### Proposed algorithms

- Isolation Forest
- Autoencoders

### Possible anomaly categories

- Unusual expenses
- Duplicate payments
- Suspicious transactions
- Vendor anomalies
- Unusual spending patterns

### Explainability requirement

An anomaly should not simply be displayed as:

> "Anomaly detected."

Instead, the system should surface supporting information such as:

- transaction,
- vendor,
- amount,
- category,
- historical comparison,
- reason / anomaly characteristics,
- confidence or anomaly score where appropriate.

---

# 18. Module 5 — Scenario Simulation

Scenario simulation is a core decision-intelligence capability.

The system should answer **what-if questions** by modifying financial assumptions and calculating the resulting impact.

### Example scenarios

#### Hiring

> What happens if we hire 3 employees this quarter?

Potential calculations:

- additional salary cost,
- revised monthly burn,
- revised runway,
- projected cash balance,
- effect on profitability.

#### Machinery purchase

> What happens if the company purchases machinery worth ₹X?

Potential calculations:

- cash outflow,
- financing impact,
- depreciation assumptions if implemented,
- projected cash balance,
- profitability impact.

#### Revenue decline

> What happens if revenue falls by 15%?

Potential calculations:

- revised revenue,
- revised profit,
- revised cash flow,
- revised runway,
- risk indicators.

#### Loan / financing

Potential calculations:

- borrowing amount,
- repayment assumptions,
- cash-flow impact,
- resulting financial position.

#### Budget reallocation

Potential calculations:

- department-wise changes,
- total expenditure,
- margin impact,
- projected cash position.

### Critical rule

Python / the financial engine performs the numerical simulation.

The LLM only explains the calculated result.

---

# 19. Module 6 — RAG

RAG is a **supporting module**, not the central contribution.

### Purpose

Retrieve relevant information from financial/business documents when a question requires contextual or policy information.

### Potential knowledge sources

- GST regulations
- HR policies
- Company financial policies
- Vendor agreements
- Contracts
- Other approved business documents

### Important distinction

RAG is appropriate for questions such as:

> "What does our company policy say about this expense?"

or:

> "What GST-related rule is relevant to this transaction?"

RAG should not be responsible for calculating:

- EBITDA,
- runway,
- cash flow,
- margins,
- forecast values,
- scenario outcomes.

Those values must come from verified computational modules.

---

# 20. Module 7 — Multi-Agent Architecture

CFOX uses specialized agents coordinated by a central Orchestrator Agent.

## Proposed agents

### 1. Orchestrator Agent

Coordinates the other agents and combines their outputs.

Responsibilities:

- Understand user request
- Identify required capabilities
- Delegate tasks
- Collect results
- Ensure evidence is available
- Merge outputs into a coherent recommendation

### 2. Analytics Agent

Uses the Financial Analytics Engine.

Handles:

- financial KPIs,
- margins,
- liquidity,
- cash flow,
- burn,
- runway,
- expenditure analysis.

### 3. Forecasting Agent

Uses the forecasting subsystem.

Handles:

- revenue forecast,
- expense forecast,
- cash-flow forecast,
- future cash balance.

### 4. Anomaly Agent

Uses anomaly detection models.

Handles:

- unusual transactions,
- duplicate payments,
- suspicious expenses,
- vendor anomalies.

### 5. Scenario Agent

Handles:

- what-if analysis,
- hiring,
- expansion,
- machinery purchase,
- revenue decline,
- financing,
- budget allocation.

### 6. RAG Agent

Retrieves relevant information from approved documents and knowledge sources.

### Agent Architecture

```text
                    USER QUERY
                         │
                         ▼
               ┌──────────────────┐
               │ Orchestrator     │
               │ Agent            │
               └────────┬─────────┘
                        │
       ┌────────────────┼─────────────────┐
       ▼                ▼                 ▼
 Analytics Agent   Forecasting Agent   Anomaly Agent
       │                │                 │
       └────────────────┼─────────────────┘
                        │
                  Scenario Agent
                        │
                    RAG Agent
                        │
                        ▼
                Evidence / Results
                        │
                        ▼
                 Orchestrator
                        │
                        ▼
                 LLM Explanation
                        │
                        ▼
                    Dashboard
```

The presentation specifically states that agents should call the Financial Analytics Engine for verified figures before responding.

---

# 21. Explainable AI and Evidence Layer

Explainability is a major requirement of CFOX.

Every recommendation should ideally be accompanied by:

- Supporting calculations
- Relevant transactions
- Financial evidence
- Confidence score
- Reasoning / explanation

### Example

Instead of:

> "You should not hire three employees."

The system should produce something conceptually like:

```text
Scenario:
Hire 3 employees.

Current runway:
X months

Additional monthly cost:
₹Y

Projected runway after hiring:
Z months

Projected cash balance:
₹A

Relevant evidence:
- Current monthly payroll
- Current cash balance
- Recent operating expenses
- Forecasted revenue

Confidence:
XX%

Explanation:
The additional payroll increases monthly burn by ₹Y,
which reduces projected runway from X months to Z months
under the selected assumptions.
```

The final business decision remains with the human user.

---

# 22. Human-in-the-Loop Principle

CFOX is a **Decision Support System**, not an autonomous financial decision-maker.

The system should:

- analyze,
- predict,
- simulate,
- explain,
- recommend.

The system should **not independently execute major financial decisions**.

The MSME owner or finance team remains responsible for the final decision.

This principle is important for:

- trust,
- accountability,
- safety,
- explainability,
- responsible AI.

---

# 23. Financial Health Score

One proposed additional feature is a **Financial Health Score**.

The score can potentially combine indicators such as:

- liquidity,
- profitability,
- cash runway,
- cash-flow stability,
- expense trends,
- anomaly levels.

The exact formula and weighting should be designed and validated during implementation rather than assumed beforehand.

Potential output:

```text
Financial Health Score: XX / 100

Key drivers:
+ Strong gross margin
+ Healthy liquidity
- Declining cash flow
- Increasing departmental expenditure
```

This should remain an interpretable decision-support indicator rather than a black-box rating.

---

# 24. Goal-Based Financial Planning

Another proposed extension is **Goal-Based Financial Planning**.

A user could specify a goal such as:

> "I want to maintain at least 6 months of runway while hiring two employees."

The system could evaluate:

- current financial state,
- projected cash flow,
- expected additional costs,
- scenario outcomes,
- constraints.

The system then presents possible scenarios and supporting evidence.

This feature should be implemented only if it fits the final project scope and timeline.

---

# 25. Financial Knowledge Graph

A separate proposal document describes a Financial Knowledge Graph as a possible component.

Potential entities include:

- Company
- Account
- Transaction
- Customer
- Vendor
- Department
- Invoice
- Employee
- Expense
- Bank Account
- GST record
- Financial metric
- Policy
- Contract

Potential relationships could represent:

```text
Company → has → Department
Department → incurs → Expense
Vendor → receives → Payment
Invoice → belongs to → Customer
Transaction → affects → Account
Transaction → associated with → Vendor
Policy → applies to → Expense Category
```

A graph could support contextual reasoning and relationship-based retrieval.

However, the currently concrete project architecture does not require a graph database for every workflow. If implemented, it should add measurable value rather than being included only for technological novelty.

---

# 26. Suggested Technology Stack

The project proposal identifies the following technologies as possible choices:

### Frontend

- React

### Backend

- FastAPI

### Database

- PostgreSQL

### Knowledge Graph — if implemented

- Neo4j

### Agent Framework

Possible options:

- LangGraph
- CrewAI

The final framework should be selected based on architecture, controllability, implementation complexity, and project requirements.

### Vector Database

Possible options:

- ChromaDB
- FAISS

### LLM

Possible options:

- OpenAI models
- Gemini
- Ollama / locally hosted models

The exact model should be finalized based on availability, cost, privacy, latency, and project constraints.

### ML / Analytics

- Python
- Pandas / NumPy as appropriate
- Prophet
- XGBoost
- LSTM
- Isolation Forest
- Autoencoders

### Explainability

Possible techniques:

- SHAP
- LIME

Not every technique needs to be implemented. The final choice should correspond to the models actually used.

---

# 27. Proposed Software Architecture

```text
Frontend / Dashboard
        │
        ▼
FastAPI Backend
        │
        ├── Authentication / User Management
        ├── Data Ingestion
        ├── Financial Analytics API
        ├── Forecasting API
        ├── Anomaly Detection API
        ├── Scenario Simulation API
        ├── Agent Orchestration API
        ├── RAG API
        └── Explanation / Recommendation API
        │
        ▼
Core Financial Intelligence Layer
        │
        ├── Financial Analytics Engine
        ├── ML Forecasting
        ├── Anomaly Detection
        ├── Scenario Engine
        └── Decision Engine
        │
        ├───────────────┐
        ▼               ▼
PostgreSQL         Vector DB / Knowledge Store
        │               │
        └───────┬───────┘
                ▼
          Agent Layer
                │
                ▼
          LLM / Explanation
```

---

# 28. Example End-to-End Query

### User asks:

> "Can we afford to hire three employees this quarter?"

### Step 1 — Orchestrator

Recognizes that the query requires:

- current financial analytics,
- payroll information,
- cash-flow forecasting,
- scenario simulation.

### Step 2 — Analytics Agent

Retrieves:

- current cash,
- current burn rate,
- current payroll,
- operating expenses,
- runway.

### Step 3 — Forecasting Agent

Produces projected financial trends.

### Step 4 — Scenario Agent

Adds the cost of three employees and recalculates:

- monthly burn,
- projected cash flow,
- runway,
- profitability / cash position.

### Step 5 — Evidence Layer

Collects:

- supporting calculations,
- relevant payroll records,
- relevant financial metrics,
- scenario assumptions.

### Step 6 — Orchestrator

Combines the results.

### Step 7 — LLM

Explains the result in natural language.

### Step 8 — Dashboard

Displays:

- current position,
- scenario,
- projected outcome,
- evidence,
- assumptions,
- confidence,
- explanation.

The human user makes the final decision.

---

# 29. Example: Revenue Drop Scenario

### User:

> "What happens if revenue falls by 15%?"

### Computational pipeline

```text
Historical Financial Data
        ↓
Current Revenue
        ↓
15% Revenue Reduction Assumption
        ↓
Scenario Simulation
        ↓
Recalculate:
    - Revenue
    - Expenses where applicable
    - Profit
    - Margin
    - Cash Flow
    - Runway
        ↓
Evidence Layer
        ↓
LLM Explanation
```

The LLM should explain the calculated outcome rather than perform the 15% calculation itself.

---

# 30. Example: Anomaly Detection

### Input

A business has hundreds or thousands of transactions.

### System

Isolation Forest / Autoencoder identifies a transaction as unusual.

### Evidence

The system retrieves:

- transaction ID,
- date,
- amount,
- vendor,
- category,
- historical comparison,
- anomaly score.

### Output

The dashboard explains why the transaction was flagged and allows the human finance user to review it.

The system should not automatically declare that a transaction is fraudulent unless there is sufficient evidence. "Anomaly" and "fraud" should remain technically distinct.

---

# 31. Example: RAG Question

### User:

> "What does our HR policy say about reimbursement?"

The RAG subsystem:

1. retrieves the relevant HR policy,
2. extracts the relevant section,
3. passes grounded context to the LLM,
4. generates an answer based on that retrieved content.

No financial calculation is required.

---

# 32. Example: Combined Financial + RAG Query

### User:

> "Can we hire two employees while staying within our company's hiring policy and maintaining at least six months of runway?"

This is a more advanced CFOX workflow.

Potential processing:

```text
User Query
    │
    ├── Scenario Agent
    │       ↓
    │   Financial simulation
    │
    ├── Analytics Agent
    │       ↓
    │   Current runway / cash position
    │
    └── RAG Agent
            ↓
        HR policy retrieval

              ↓
        Evidence Layer
              ↓
        Orchestrator
              ↓
        LLM Explanation
              ↓
        Human Decision
```

This illustrates why CFOX combines computational analytics, document retrieval and multi-agent orchestration.

---

# 33. Decision Engine

The Decision Engine sits between analytical computation and natural-language explanation.

It should translate analytical results into structured decision-support outputs.

Potential decision categories:

- Financial health
- Cash-flow risk
- Expense risk
- Forecast risk
- Scenario impact
- Anomaly review
- Budget concerns

The Decision Engine should work from verified outputs rather than free-form LLM reasoning.

---

# 34. Evidence Object Concept

A useful internal representation could be a structured evidence object.

Example:

```json
{
  "decision_type": "hiring_scenario",
  "scenario": {
    "employees_added": 3,
    "period": "quarter"
  },
  "metrics": {
    "current_runway_months": 8.2,
    "projected_runway_months": 6.4,
    "additional_monthly_cost": 180000
  },
  "supporting_transactions": [
    "transaction_id_123",
    "transaction_id_456"
  ],
  "assumptions": [
    "salary remains constant",
    "current revenue trend continues"
  ],
  "confidence": 0.87
}
```

The exact schema is implementation-dependent.

The important principle is that the LLM receives structured, verified evidence.

---

# 35. Reliability / Safety Principles

CFOX should follow these principles:

### 1. Computation before explanation

Financial values must come from code/models.

### 2. Evidence-backed recommendations

Recommendations should reference supporting information.

### 3. Explicit assumptions

Scenario outputs should clearly state assumptions.

### 4. Human approval

Final decisions remain with the user.

### 5. Separation of anomaly and fraud

An anomaly is not automatically fraud.

### 6. Confidence and uncertainty

Forecasts and recommendations should communicate uncertainty where possible.

### 7. No unsupported numerical claims

The LLM should not invent financial figures.

### 8. Auditability

Important outputs should be traceable to calculations and data.

---

# 36. Expected Features

The intended system may include:

- Financial KPI dashboard
- Cash-flow analysis
- Cash runway calculation
- Revenue / expense forecasting
- Anomaly detection
- Department-wise spending analysis
- Scenario simulation
- Hiring scenario
- Machinery purchase scenario
- Revenue decline scenario
- Loan / financing scenario
- Budget reallocation scenario
- Financial Q&A
- RAG-based policy/document answers
- Explainable recommendations
- Supporting transaction display
- Confidence indicators
- Financial Health Score
- Natural-language interaction
- AI-generated financial reports

The final feature set should be constrained according to the project timeline and implementation feasibility.

---

# 37. Dashboard Concept

The dashboard can contain sections such as:

## Financial Overview

- Revenue
- Expenses
- Profit
- Cash
- Burn rate
- Runway
- Liquidity
- Margins

## Forecast

- Revenue forecast
- Expense forecast
- Cash-flow forecast
- Future cash balance

## Anomalies

- Flagged transactions
- Vendor anomalies
- Unusual expenses
- Duplicate payments

## Scenario Simulator

Inputs:

- Scenario type
- Amount / percentage
- Time period
- Other assumptions

Outputs:

- Projected cash
- Profit impact
- Runway
- Margin
- Risk indicators

## AI Decision Assistant

Natural-language questions and evidence-backed responses.

## Evidence

- Supporting calculations
- Transactions
- Assumptions
- Confidence

---

# 38. Suggested Database Entities

A relational database could include tables/entities such as:

```text
users
companies
accounts
transactions
vendors
customers
departments
invoices
employees
expenses
budgets
financial_metrics
forecasts
anomalies
scenarios
scenario_results
recommendations
evidence
documents
policies
```

This is a conceptual schema, not a finalized database design.

---

# 39. Potential API Structure

If FastAPI is used, a conceptual API structure could be:

```text
/api
    /auth
    /companies
    /upload
    /transactions
    /analytics
    /forecast
    /anomalies
    /scenarios
    /agents
    /rag
    /recommendations
    /evidence
    /dashboard
```

Example conceptual endpoints:

```text
POST /upload/financial-data
GET  /analytics/summary
GET  /analytics/cash-flow
GET  /analytics/runway
POST /forecast/revenue
POST /forecast/cash-flow
GET  /anomalies
POST /scenarios/simulate
POST /assistant/query
GET  /recommendations
GET  /recommendations/{id}/evidence
```

These are suggested interfaces, not currently implemented APIs.

---

# 40. ML Evaluation

The project should evaluate models rather than merely demonstrating that they run.

## Forecasting

Possible metrics:

- MAE
- RMSE
- MAPE
- appropriate time-series validation

## Anomaly Detection

Possible evaluation approaches:

- precision / recall if labeled anomalies exist,
- manual validation,
- synthetic anomaly testing,
- false-positive analysis.

## Scenario Simulation

Evaluation should focus on:

- correctness of calculations,
- consistency,
- assumption handling,
- edge cases.

## LLM / Explanation

Potential qualitative criteria:

- factual grounding,
- numerical consistency,
- evidence citation,
- absence of unsupported claims,
- explanation quality.

---

# 41. Research Contribution

The project's research contribution is primarily **integration and engineering of a trustworthy decision-intelligence pipeline**, rather than inventing a completely new ML algorithm.

The proposed contribution is the combination of:

1. Financial analytics,
2. Predictive forecasting,
3. Anomaly detection,
4. Scenario simulation,
5. Multi-agent coordination,
6. Evidence-backed decision logic,
7. Explainable AI,
8. RAG for contextual documents,
9. Human-in-the-loop financial decision support,

within an Indian MSME-focused architecture.

The project proposal estimates that approximately **75–80% of the project is intended to consist of original engineering and ML work**, with the LLM functioning primarily as the conversational/explanation interface.

---

# 42. Technical Novelty

The novelty should be presented carefully.

CFOX does **not** claim that:

- LLMs are new,
- forecasting is new,
- anomaly detection is new,
- RAG is new,
- multi-agent systems are new.

Instead, the novelty lies in the **system-level integration and grounding** of these capabilities for financial decision intelligence.

Key differentiators:

### 1. Computation-first architecture

Verified financial computations occur before LLM explanation.

### 2. Multi-agent specialization

Different analytical tasks are handled by specialized agents.

### 3. Scenario-based decision support

The system evaluates business decisions rather than merely reporting history.

### 4. Evidence-backed explainability

Recommendations are tied to financial calculations and transactions.

### 5. Indian MSME orientation

The data model and workflows consider Tally, GST, UPI, bank statements and Indian SME practices.

### 6. Human-in-the-loop

The system supports decisions rather than autonomously executing them.

---

# 43. Existing Systems Considered

The project presentation / proposal discusses the following existing systems:

- TallyPrime
- Zoho Books
- QuickBooks
- Microsoft Copilot for Finance
- SAP ERP
- Oracle NetSuite

These systems should not be described as "bad" or "useless."

The project positioning is that CFOX focuses on an additional layer of:

**predictive + scenario-based + explainable + evidence-backed decision intelligence**

especially for Indian MSMEs.

---

# 44. Industry Context

The project presentation references industry movement such as:

- Microsoft's Copilot for Finance
- Intuit's AI-driven QuickBooks assistant

These examples are used to indicate growing industry readiness for AI-assisted financial decision support.

They do **not** establish that CFOX is identical to those products.

---

# 45. Project Scope

## In Scope

### Data

- Financial transaction data
- Tally exports
- Excel/CSV ledgers
- Bank statements
- GST-related records
- Invoices
- Payroll
- Budgets

### Analytics

- Cash flow
- Burn rate
- Runway
- EBITDA
- Gross margin
- Net profit margin
- Liquidity ratios
- Department-wise expenditure

### ML

- Financial forecasting
- Anomaly detection

### Decision Intelligence

- Scenario simulation
- Recommendations
- Evidence generation
- Financial health analysis

### AI

- Multi-agent orchestration
- RAG
- LLM-based explanation

### Interface

- Interactive dashboard
- Natural-language financial assistant

---

# 46. Potential Out-of-Scope / Future Scope

Depending on the final implementation schedule, the following may be future scope:

- Direct live banking integrations
- Automatic financial transactions
- Fully autonomous financial decisions
- Live tax filing
- Real-world loan applications
- Production SaaS deployment
- Full ERP replacement
- Voice-enabled AI CFO
- Large-scale enterprise deployment
- Automated investment execution
- Real-time banking APIs
- ESG reporting

The proposal also mentions future possibilities including ERP integration, SaaS deployment, tax advisory, banking APIs, ESG reporting and voice-enabled AI CFO.

---

# 47. Development Strategy

A sensible development sequence is:

## Phase 1 — Requirements and Dataset

- Define financial schema
- Define supported input format
- Create / obtain representative anonymized or synthetic MSME dataset
- Define target use cases

## Phase 2 — Data Pipeline

- Upload
- Validation
- Cleaning
- Normalization
- Storage

## Phase 3 — Financial Analytics

Implement:

- revenue
- expenses
- cash flow
- burn
- runway
- margins
- liquidity
- department spending

## Phase 4 — ML

Implement and compare:

- forecasting models
- anomaly detection models

## Phase 5 — Scenario Engine

Implement:

- hiring
- revenue change
- machinery
- loan
- budget allocation

## Phase 6 — Decision Engine

Convert analytical outputs into structured decision-support results.

## Phase 7 — Multi-Agent Layer

Introduce:

- Orchestrator
- Analytics Agent
- Forecasting Agent
- Anomaly Agent
- Scenario Agent
- RAG Agent

## Phase 8 — Explainability / Evidence

Connect calculations and transactions to recommendations.

## Phase 9 — RAG

Add document retrieval for policy/regulation/context questions.

## Phase 10 — Dashboard

Build the final user interface.

## Phase 11 — Testing / Evaluation

Test:

- numerical correctness,
- model performance,
- anomaly quality,
- scenario correctness,
- evidence grounding,
- LLM hallucination resistance,
- usability.

---

# 48. Dataset Strategy

The project may use:

- anonymized datasets,
- synthetic MSME transaction data,
- publicly available financial datasets where appropriate,
- generated test scenarios.

If real company financial data is used, privacy and confidentiality must be preserved.

A synthetic dataset can be intentionally designed to contain:

- normal transactions,
- seasonal revenue,
- recurring expenses,
- departmental spending,
- vendor transactions,
- payroll,
- anomalies,
- duplicate payments,
- revenue shocks.

This would allow controlled evaluation of the system.

---

# 49. Synthetic Data Design Example

A transaction record could contain:

```text
transaction_id
date
company_id
account
transaction_type
amount
vendor
customer
department
category
payment_method
invoice_id
gst_amount
description
```

Additional tables could represent:

```text
employees
vendors
customers
invoices
budgets
bank_accounts
```

The exact schema should be finalized during implementation.

---

# 50. Important Terminology

### Financial Decision Intelligence

Using financial data, analytics, prediction and scenario analysis to support business decisions.

### Multi-Agent AI

An architecture in which multiple specialized AI agents perform different tasks and coordinate through an orchestrator.

### Explainable AI

Methods that make model outputs or recommendations understandable by showing relevant evidence, drivers, calculations or reasoning.

### RAG

Retrieval-Augmented Generation: retrieving relevant information from an external knowledge base before generating a response.

### Scenario Simulation

Computing the financial impact of hypothetical changes.

### Financial Analytics Engine

The computational subsystem that calculates verified financial metrics.

### Evidence Layer

The layer that connects recommendations to supporting calculations, transactions and assumptions.

### Human-in-the-Loop

A design in which humans retain control over important decisions while AI provides analysis and recommendations.

### Virtual CFO

An AI-powered decision-support system designed to assist with financial analysis and planning.

---

# 51. Important Architectural Rule for Future AI Developers

Any AI model working on CFOX must preserve the following separation:

```text
                    TRUSTED COMPUTATION
                           │
                           ▼
             ┌───────────────────────────┐
             │ Financial Analytics       │
             │ ML Forecasting             │
             │ Anomaly Detection         │
             │ Scenario Simulation       │
             └─────────────┬─────────────┘
                           │
                           ▼
                   Decision Engine
                           │
                           ▼
                    Evidence Layer
                           │
                           ▼
                     LLM / RAG
                           │
                           ▼
                     Explanation
```

Do **not** redesign CFOX into:

```text
User → LLM → guessed financial answer
```

That would undermine the project's main technical positioning.

---

# 52. Example Recommendation Object

A structured recommendation could conceptually look like:

```json
{
  "recommendation": "Review hiring scenario before proceeding",
  "decision_area": "Hiring",
  "scenario": {
    "employees": 3,
    "period": "quarter"
  },
  "current_metrics": {
    "cash": 0,
    "burn_rate": 0,
    "runway_months": 0
  },
  "projected_metrics": {
    "cash": 0,
    "burn_rate": 0,
    "runway_months": 0
  },
  "financial_impact": {
    "additional_monthly_cost": 0,
    "projected_profit_change": 0
  },
  "assumptions": [],
  "supporting_transactions": [],
  "confidence": 0.0,
  "explanation": ""
}
```

The zero values are placeholders only; actual values must come from the financial engine.

---

# 53. Questions CFOX Should Be Able to Handle

### Financial health

- What is our current financial health?
- What is our cash runway?
- What is our burn rate?
- Which departments spend the most?

### Forecasting

- What will our cash balance look like next quarter?
- What is the expected revenue trend?
- Are expenses expected to increase?

### Anomalies

- Which transactions look unusual?
- Are there duplicate payments?
- Which vendors have unusual activity?

### Scenarios

- Can we afford three new employees?
- What if revenue drops by 15%?
- What happens if we buy machinery worth ₹20 lakh?
- What happens if we take a loan?
- What if we reduce the marketing budget?

### Documents / policies

- What does our reimbursement policy say?
- Which GST rule is relevant?
- What does the vendor contract say?

### Combined questions

- Can we hire employees while maintaining six months of runway and complying with company policy?
- What financial risks should we investigate before expansion?

---

# 54. Limitations to Acknowledge

CFOX should explicitly acknowledge that:

1. Forecasting is inherently uncertain.
2. Predictions depend on data quality.
3. Synthetic data may not perfectly represent real businesses.
4. Financial recommendations depend on assumptions.
5. Anomaly detection does not automatically prove fraud.
6. RAG quality depends on the quality of source documents.
7. LLM explanations can still contain errors and must be grounded.
8. The system is a decision-support tool and not a substitute for professional financial/legal/tax advice.
9. Indian tax and regulatory information can change and should be sourced from current authoritative material when used operationally.
10. Production deployment would require stronger security, authentication, authorization, auditing and privacy controls.

---

# 55. Security and Privacy Considerations

Because financial data is sensitive, an eventual production system should consider:

- authentication,
- authorization,
- role-based access,
- encryption,
- secure file uploads,
- database access controls,
- audit logs,
- data retention policies,
- anonymization,
- protection of bank/account information,
- protection of personally identifiable information,
- secure LLM/API usage.

For the academic prototype, the team should preferably use synthetic or anonymized data.

---

# 56. Research Evaluation Questions

The project can be evaluated through questions such as:

### Q1. Does the Financial Analytics Engine calculate financial metrics correctly?

Compare against manually validated calculations.

### Q2. Which forecasting model performs best on the selected dataset?

Compare candidate models using appropriate time-series metrics.

### Q3. How effectively does the system identify injected anomalies?

Measure detection quality where ground truth is available.

### Q4. Are scenario calculations numerically correct?

Compare outputs against independently calculated expected values.

### Q5. Does explainability improve trust and traceability?

Evaluate whether users can identify the evidence behind recommendations.

### Q6. Does the multi-agent architecture improve modularity and task separation?

Compare the structured architecture against a single-agent or direct-LLM baseline where practical.

### Q7. Does grounding reduce unsupported financial claims?

Test LLM outputs against verified computational values and retrieved evidence.

---

# 57. Possible Baselines

For research evaluation, potential baselines include:

### Baseline A — Traditional calculation system

Financial metrics without AI explanation.

### Baseline B — Forecast-only system

Forecasting without multi-agent decision support.

### Baseline C — Generic LLM / RAG assistant

Natural-language financial Q&A without a verified financial computation pipeline.

### Proposed system

```text
Analytics
+
Forecasting
+
Anomaly Detection
+
Scenario Simulation
+
Multi-Agent Orchestration
+
Evidence
+
RAG
+
Explainable LLM
```

This comparison can demonstrate the value of the integrated architecture.

---

# 58. Project Deliverables

Expected final deliverables:

1. Working CFOX web application
2. Financial data ingestion pipeline
3. Financial Analytics Engine
4. Forecasting subsystem
5. Anomaly detection subsystem
6. Scenario simulation engine
7. Multi-agent orchestration layer
8. RAG module
9. Evidence / explainability layer
10. Interactive dashboard
11. Dataset / test data
12. Evaluation results
13. Project report
14. Research paper / publication submission if pursued
15. Presentation and demonstration

---

# 59. Expected Outcomes

The project aims to deliver:

- A working AI-powered Financial Decision Intelligence platform for Indian MSMEs.
- Accurate computation of core financial indicators.
- Forecasting of revenue, expenses and cash flow.
- Detection of anomalous financial transactions.
- Scenario simulation for business decisions.
- Explainable financial recommendations.
- Evidence-backed natural-language financial assistance.
- An interactive dashboard.
- Human-in-the-loop financial decision support.

---

# 60. Expected Demonstration Flow

A strong final demonstration could follow this sequence:

### Demo 1 — Upload

Upload a Tally/Excel-style financial dataset.

### Demo 2 — Dashboard

Show:

- revenue,
- expenses,
- cash,
- margins,
- burn,
- runway.

### Demo 3 — Forecast

Show predicted:

- revenue,
- expenses,
- cash flow.

### Demo 4 — Anomaly

Show an unusual transaction and its evidence.

### Demo 5 — Scenario

Ask:

> "What happens if revenue falls by 15%?"

Show before/after metrics.

### Demo 6 — Multi-Agent

Show the request being routed to appropriate agents.

### Demo 7 — Explainability

Show:

- calculation,
- supporting transactions,
- assumptions,
- confidence,
- explanation.

### Demo 8 — RAG

Ask a company-policy/GST-related question and show the retrieved source context.

### Demo 9 — Human Decision

Show that CFOX provides a recommendation but does not execute the financial decision.

---

# 61. Suggested Final System Flow

```text
                         CFOX
                          │
              ┌───────────┴───────────┐
              │                       │
       Financial Data            Documents
              │                       │
              ▼                       ▼
        Data Pipeline              RAG Store
              │                       │
              ▼                       │
   Financial Analytics Engine         │
              │                       │
       ┌──────┼────────┐              │
       ▼      ▼        ▼              │
   Forecast  Anomaly  Scenario        │
       │      │        │              │
       └──────┼────────┘              │
              ▼                       ▼
         Decision Engine ◄──────── RAG Agent
              │
              ▼
       Evidence Layer
              │
              ▼
       Multi-Agent Orchestrator
              │
              ▼
        LLM Explanation
              │
              ▼
          Dashboard
              │
              ▼
       HUMAN DECISION MAKER
```

---

# 62. Key Design Philosophy

The project should follow these principles:

### Compute first

Financial numbers are calculated by deterministic code and validated models.

### Explain second

The LLM converts verified results into understandable language.

### Evidence always

Recommendations should have supporting evidence wherever possible.

### Simulate before deciding

Business decisions should be evaluated through what-if scenarios where applicable.

### Specialized agents

Use agents for clearly separated responsibilities rather than creating unnecessary agents.

### Human control

AI assists the finance team; it does not replace the final decision-maker.

### Indian MSME focus

Data formats, workflows and examples should remain relevant to the Indian MSME environment.

### Research over buzzwords

Each AI component should have a measurable purpose and evaluation criterion.

---

# 63. What Makes This a Major Project Rather Than a Chatbot

The project has substantial non-LLM engineering work:

```text
Data ingestion
      +
Data cleaning
      +
Financial computation
      +
ML forecasting
      +
Anomaly detection
      +
Scenario simulation
      +
Decision logic
      +
Multi-agent orchestration
      +
Evidence generation
      +
RAG
      +
Explainability
      +
Dashboard
```

The project proposal explicitly emphasizes that the originality lies in the **financial analytics engine, ML models, scenario simulation and decision engine**, while RAG is only a supporting component.

---

# 64. Current Project Naming

Use the following title consistently unless the college requires a different title:

> **CFOX: Multi-Agent Explainable Finance Decision Intelligence**

A longer descriptive title may be used in reports/presentations:

> **An Explainable Multi-Agent AI Framework for Financial Decision Intelligence and Scenario Simulation for Indian MSMEs**

Another positioning phrase used in project material:

> **AI-Powered Financial Decision Intelligence Platform for Indian MSMEs**

The title "Virtual AI CFO" can be used as a product description, but the formal project title should remain CFOX.

---

# 65. Project Acronym

**CFOX** is the project/product name.

The project can be described as an AI-powered CFO-style decision intelligence platform.

The exact expansion of the acronym is not formally specified in the supplied project documents; therefore, future documentation should avoid inventing an unofficial expansion unless the team decides and standardizes one.

---

# 66. Reference Material Supplied by the Team

The project presentation provides six research-paper links:

1. https://arxiv.org/abs/2306.06031
2. https://arxiv.org/abs/2508.17906
3. https://arxiv.org/abs/2504.15800
4. https://arxiv.org/abs/2303.17564
5. https://arxiv.org/abs/2402.02315
6. https://arxiv.org/abs/2308.08155

These links should be treated as the team's supplied reference-paper list. Before citing a paper in an academic report, verify its exact title, authors, venue/status and relevance from the source itself.

---

# 67. Academic Abstract Version

CFOX is an AI-powered Financial Decision Intelligence platform designed to support strategic financial decision-making for Indian MSMEs. Traditional accounting systems primarily focus on transaction recording, reporting and compliance, leaving forward-looking analysis and scenario-based planning to manual processes or costly professional services. CFOX addresses this gap through a modular architecture combining a Python-based Financial Analytics Engine, machine-learning forecasting, anomaly detection, scenario simulation, Retrieval-Augmented Generation and Multi-Agent AI. The system processes financial data such as Tally exports, Excel ledgers, GST records, bank statements, invoices, payroll and budgets to calculate verified financial indicators and predict future financial conditions. Specialized agents coordinate analytics, forecasting, anomaly analysis, scenario simulation and document retrieval. An evidence layer connects recommendations to supporting calculations, transactions and assumptions. The LLM is restricted primarily to explanation and natural-language interaction and does not independently calculate financial figures. Explainable AI and human-in-the-loop design ensure that recommendations remain transparent, auditable and advisory. The system aims to provide accessible financial decision intelligence for MSMEs while preserving human control over final business decisions.

---

# 68. Short Project Description

**CFOX is a Multi-Agent AI-based Financial Decision Intelligence platform for Indian MSMEs that combines financial analytics, forecasting, anomaly detection, scenario simulation, RAG and explainable AI to provide evidence-backed financial recommendations while keeping the human decision-maker in control.**

---

# 69. One-Line Pitch

> **CFOX turns MSME financial data into forecasted, simulated and explainable decision intelligence — not just bookkeeping reports.**

---

# 70. Important Instructions for Any AI Working on CFOX

If another AI model receives this file, it should follow these rules when helping with the project:

1. Treat CFOX as a **financial decision-support system**, not a generic chatbot.
2. Keep the **Financial Analytics Engine** central to the architecture.
3. Never make the LLM responsible for authoritative financial calculations.
4. Treat RAG as a supporting component.
5. Preserve the **Multi-Agent architecture** with an Orchestrator and specialized agents.
6. Preserve the **human-in-the-loop** principle.
7. Recommendations should be evidence-backed.
8. Distinguish **anomaly detection** from proof of fraud.
9. Clearly state assumptions in scenario simulations.
10. Do not invent datasets, results, model accuracies or implementation details that have not actually been established.
11. If a component is proposed but not yet implemented, label it as **proposed / planned**, not completed.
12. When suggesting technologies, distinguish the currently proposed stack from technologies that are merely alternatives.
13. Maintain the **Indian MSME context**.
14. Avoid turning the project into a simple RAG-based finance chatbot.
15. Keep the project's research contribution focused on the integrated architecture and evidence-grounded decision intelligence.
16. When generating code, ensure numerical financial logic remains deterministic, testable and independent from LLM text generation.
17. When generating academic content, distinguish documented project facts from new suggestions or assumptions.
18. Do not claim that the system provides professional financial, tax or legal advice.
19. For real-world regulatory information, use current authoritative sources.
20. Preserve explainability, traceability and human oversight throughout the system.

---

# 71. Current Project Status Interpretation

Based on the supplied project materials, CFOX is at the **project definition / topic approval / architecture planning stage**.

The presentation establishes:

- the problem,
- motivation,
- research gap,
- proposed architecture,
- major modules,
- multi-agent design,
- explainability approach,
- expected outcomes.

It does **not** establish that every proposed component has already been implemented or experimentally validated.

Therefore, future AI-generated project documentation should use terminology such as:

- "proposed",
- "planned",
- "will implement",
- "targeted",
- "expected",

until the team has actually completed and tested the corresponding component.

---

# 72. Final Mental Model

If an AI needs to understand CFOX in the shortest possible way, use this mental model:

```text
CFOX
│
├── Target
│   └── Indian MSMEs
│
├── Problem
│   └── Accounting tools record history but provide limited
│       forward-looking decision intelligence
│
├── Input
│   ├── Tally exports
│   ├── Excel ledgers
│   ├── GST records
│   ├── Bank statements
│   ├── Invoices
│   ├── Payroll
│   └── Budgets
│
├── Core Computation
│   ├── Financial Analytics
│   ├── Forecasting
│   ├── Anomaly Detection
│   └── Scenario Simulation
│
├── AI Layer
│   ├── Orchestrator Agent
│   ├── Analytics Agent
│   ├── Forecasting Agent
│   ├── Anomaly Agent
│   ├── Scenario Agent
│   └── RAG Agent
│
├── Trust Layer
│   ├── Evidence
│   ├── Supporting Transactions
│   ├── Calculations
│   ├── Assumptions
│   └── Confidence
│
├── LLM
│   └── Explain verified results in natural language
│
├── Interface
│   └── Dashboard + Financial Assistant
│
└── Philosophy
    └── AI advises; humans decide.
```

---

## End of CFOX Project Context
