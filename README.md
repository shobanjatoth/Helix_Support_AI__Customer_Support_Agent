# Helix-Support-AI (Customer_Support_Agent)

# Helix Support AI – Multi-Agent Customer Support Platform

An AI-powered customer support platform built with **FastAPI, React, LangGraph, RAG, and Large Language Models (LLMs)**. The system uses a supervisor-based multi-agent architecture to organize customer-support tasks such as order lookup, policy assistance, refund eligibility assessment, and human-agent escalation.

## Project Overview

Helix Support AI is designed to automate customer-support operations through specialized AI components coordinated by a supervisor workflow.

The platform combines:

- Supervisor-based agent orchestration using LangGraph.
- Retrieval-Augmented Generation (RAG) for policy-related questions.
- Order lookup and delivery information retrieval.
- Refund eligibility assessment.
- Automated support-ticket creation and escalation.
- LLM-powered response generation.
- Authentication and role-based access control.
- AI observability and evaluation.

## Multi-Agent Architecture

The intended architecture uses a supervisor to classify and route customer requests to specialized agents.

```mermaid
flowchart TD
    A[Customer Query] --> B[Intent Classification]
    B --> C[Supervisor]
    C --> D[Order Agent]
    C --> E[Policy Agent]
    C --> F[Refund Agent]
    C --> G[Escalation Agent]
    D --> H[Response Generation]
    E --> H
    F --> H
    G --> I[Human Support Ticket]
    H --> J[Customer Response]
```

### Specialized Agents

| Agent | Responsibility |
|---|---|
| Supervisor Agent | Selects the appropriate workflow based on customer intent. |
| Order Agent | Retrieves order information and verifies order ownership. |
| Policy Agent | Retrieves relevant customer-support policies using RAG. |
| Refund Agent | Evaluates refund eligibility based on order and policy conditions. |
| Escalation Agent | Creates support tickets for requests requiring human assistance. |
| Response Generation | Generates customer-facing responses using retrieved information. |



## Key Features

### AI Customer Support
- Intent-based customer request classification.
- Supervisor-based workflow routing.
- LLM-powered response generation.
- Context-aware support conversations.

### Retrieval-Augmented Generation
- Pinecone vector database.
- `llama-text-embed-v2` embeddings.
- Policy document ingestion and retrieval.
- Retrieved context and source references for policy responses.

### Order Management
- Customer order lookup.
- Order ownership verification.
- Order and delivery status retrieval.
- Shipment information handling.

### Refund Assessment
- Refund eligibility checks.
- Delivery and payment verification.
- Return-window validation.
- Human approval requirement for refund processing.

### Human-Agent Escalation
- Automated support-ticket creation.
- Ticket assignment and status management.
- Priority-based escalation.
- Existing active-ticket handling.

### Security
- JWT-based authentication.
- Access and refresh tokens.
- Role-based access control.
- Customer data ownership validation.

### Observability and Evaluation
- Langfuse tracing.
- Prometheus metrics.
- RAGAS evaluation.
- Custom intent, routing, order, and escalation evaluations.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Agent orchestration | LangGraph |
| LLMs | Groq, Gemini |
| LLM framework | LangChain |
| RAG | Pinecone, llama-text-embed-v2 |
| Database | PostgreSQL |
| Caching / approval storage | Redis, Upstash |
| Authentication | JWT |
| Observability | Langfuse, Prometheus, Grafana |
| Evaluation | RAGAS, Pytest |
| Deployment | Vercel, Render |
| CI/CD | GitHub Actions |
| Containers | Docker, Docker Compose |

## Project Structure

```text
Helix_Support_AI/
│
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── graph.py
│   │   │   ├── state.py
│   │   │   ├── intent_node.py
│   │   │   ├── supervisor_node.py
│   │   │   ├── order_agent.py
│   │   │   ├── policy_agent.py
│   │   │   ├── refund_agent.py
│   │   │   ├── order_node.py
│   │   │   ├── rag_node.py
│   │   │   ├── llm_node.py
│   │   │   └── escalation_node.py
│   │   │
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── alembic/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── prometheus/
├── docker-compose.yml
├── vercel.json
└── README.md
```

## Local Setup

### Prerequisites

- Python 3.12
- Node.js and npm
- PostgreSQL
- Pinecone account and API key
- Groq API key
- Gemini API key

### 1. Clone the repository

```bash
git clone https://github.com/shobanjatoth/Helix_Support_AI__Customer_Support_Agent.git
cd Helix_Support_AI__Customer_Support_Agent
```

### 2. Backend setup

```powershell
cd backend

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Configure the required environment variables in your backend `.env` file.

Run database migrations:

```powershell
alembic upgrade head
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Backend API: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### 3. Frontend setup

Open another terminal:

```powershell
cd frontend

npm install
npm run dev
```

Frontend: `http://localhost:5173`

## Monitoring

Helix Support AI includes observability and metrics collection.

- **Langfuse:** LLM tracing and workflow observability.
- **Prometheus:** Backend metrics collection.
- **Grafana:** Metrics visualization and dashboard monitoring.

Prometheus metrics endpoint:

`http://localhost:8000/metrics`

## Testing

Run backend tests:

```powershell
cd backend
pytest -v
```

The backend test suite has previously passed **156 tests**.

The project also includes custom evaluation workflows for intent classification, graph routing, order lookup, escalation, and RAG quality.

## RAG Evaluation Results

One recorded RAGAS evaluation run produced the following results:

| Metric | Score |
|---|---:|
| Faithfulness | 0.8045 |
| Answer Relevancy | 0.8634 |
| Context Precision | 0.8722 |
| Context Recall | 1.0000 |
| Answer Correctness | 0.4907 |

These results represent an evaluation run and may vary with changes to the dataset, retrieval configuration, and prompts.

## Deployment and CI/CD

- Backend deployment: Render.
- Frontend deployment: Vercel.
- Continuous integration: GitHub Actions.
- Automated backend tests and frontend build validation.

## Future Improvements

- Complete supervisor-to-specialist-agent integration in LangGraph.
- Add refund-agent routing and execution.
- Implement structured agent-to-agent handoffs.
- Improve response validation and quality review.
- Expand multi-agent evaluation and observability.
- Enhance Grafana dashboards.

## Author

**Shoban Babu Jatoth**

- GitHub: https://github.com/shobanjatoth
- LinkedIn: https://linkedin.com/in/shobanjatoth

---

*Helix Support AI – A supervisor-based multi-agent customer support platform built with LangGraph and Retrieval-Augmented Generation.*
