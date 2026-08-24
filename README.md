# Enterprise AI Operating System

> A production-oriented AI application architecture for enterprise task automation, multi-agent orchestration, LLM execution, document intelligence, and Retrieval-Augmented Generation (RAG).

[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-API%20Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![RAG](https://img.shields.io/badge/AI-RAG%20Pipeline-purple)]()
[![Tests](https://img.shields.io/badge/Tests-Pytest-orange?logo=pytest)]()

---

## Overview

The **Enterprise AI Operating System** is an AI application platform designed to demonstrate how modern enterprise AI systems can be structured beyond a simple chatbot.

The platform combines:

- Task management
- Capability-based agent selection
- Multi-agent execution
- LLM provider abstraction
- Execution tracking
- Retry handling
- Enterprise document ingestion
- Document chunking
- Semantic retrieval
- Embeddings
- Retrieval-Augmented Generation (RAG)
- PostgreSQL persistence
- React frontend
- Automated testing

The core objective is to create a modular architecture where AI capabilities can evolve independently without tightly coupling the application to a single model, agent, or workflow.

---

# Why This Project?

Many AI applications follow a simple architecture:

```text
User
  ↓
Prompt
  ↓
LLM
  ↓
Response
That approach becomes difficult to manage when an application needs:

Multiple specialized agents
Persistent task execution
Different LLM providers
Enterprise documents
Grounded responses
Execution history
Retry handling
Testable business logic
A maintainable backend architecture

This project explores a more structured architecture:
                         ┌──────────────────────┐
                         │     React Frontend   │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │    FastAPI Backend   │
                         └──────────┬───────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                ▼                   ▼                   ▼
        ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
        │ Task System  │    │ Agent System │    │ Document     │
        │              │    │              │    │ Intelligence │
        └──────┬───────┘    └──────┬───────┘    └──────┬───────┘
               │                   │                   │
               │                   ▼                   ▼
               │            ┌──────────────┐    ┌──────────────┐
               │            │ Agent Runner │    │ RAG Pipeline │
               │            └──────┬───────┘    └──────┬───────┘
               │                   │                   │
               └───────────────────┼───────────────────┘
                                   ▼
                         ┌──────────────────────┐
                         │    LLM Provider     │
                         │ Groq / OpenAI / Mock│
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │     PostgreSQL       │
                         └──────────────────────┘
Key Capabilities
1. Task Management

The platform provides an API-driven task system.

Tasks can be:

Created
Retrieved
Assigned to agents
Executed
Tracked through execution records

The task layer provides the entry point for AI-powered workflows.

2. Capability-Based Agent Selection

The platform contains an agent-selection service that evaluates available agents and their capabilities against the requested task.
Example:
Task
 │
 ▼
Agent Selector
 │
 ├── Planner Agent
 ├── Execution Agent
 └── Research Agent
 │
 ▼
Best Matching Agent
This creates a foundation for specialized AI workers instead of relying on a single general-purpose agent.
3. Multi-Agent Execution

The execution pipeline separates task management from AI execution.
Task
  ↓
Agent Selection
  ↓
Selected Agent
  ↓
Agent Runner
  ↓
LLM Provider
  ↓
Result
  ↓
Execution Record
Execution records contain information such as:

Task
Agent
Execution status
Result
Start timestamp
Completion timestamp

The architecture also supports retry handling.

4. LLM Provider Abstraction

The AI engine is intentionally separated from individual LLM providers.

Current provider architecture includes:
                 Provider Factory
                       │
          ┌──────  ┼────────────┐
          ▼            ▼            ▼
        Mock         Groq         OpenAI
This design allows the application to change or add LLM providers without rewriting the core execution system.

5. Retrieval-Augmented Generation

The project implements a document-grounded RAG pipeline.
             Document
                 │
                 ▼
          Text Extraction
                 │
                 ▼
             Chunking
                 │
                 ▼
        Embedding Generation
                 │
                 ▼
        PostgreSQL Persistence
                 │
                 │
User Query ──────┘
     │
     ▼
Query Embedding
     │
     ▼
Cosine Similarity Retrieval
     │
     ▼
Top-K Relevant Chunks
     │
     ▼
Context Assembly
     │
     ▼
Grounded Prompt
     │
     ▼
       LLM
     │
     ▼
AI Response
The RAG pipeline is designed to ground responses in retrieved enterprise document context.

When the available context is insufficient, the prompting strategy instructs the model not to invent unsupported information.
6. Document Intelligence

The document subsystem supports enterprise document processing.

Supported formats include:

TXT
PDF
DOCX

Processing flow:

Upload
  ↓
File Validation
  ↓
File Storage
  ↓
Text Extraction
  ↓
Chunking
  ↓
Embedding Generation
  ↓
Persistence
  ↓
Retrieval
7. Embedding and Retrieval Architecture

The project uses:

Embedding model

BAAI/bge-small-en-v1.5

Embedding dimension

384

Embeddings are persisted with document chunks in PostgreSQL.

Similarity retrieval is implemented using cosine similarity.

This implementation intentionally avoids requiring pgvector, making the current system easier to run in a standard PostgreSQL environment.

Architecture

The backend follows a layered architecture:

API Layer
    ↓
Service Layer
    ↓
Repository Layer
    ↓
SQLAlchemy Models

    ↓
PostgreSQL

API Layer

Responsible for:

HTTP endpoints
Request handling
Response serialization
API routing
Service Layer

Contains application/business logic such as:

Task management
Agent selection
Agent execution
Document processing
Embedding generation
Retrieval
RAG context construction
Repository Layer

Provides database access abstraction for:

Tasks
Agents
Executions
Documents
Document chunks
Model Layer

Uses SQLAlchemy models to represent persistent entities.


Technology Stack

| Layer           | Technology             |
| --------------- | ---------------------- |
| Frontend        | React + Vite           |
| Backend         | FastAPI                |
| Language        | Python                 |
| Database        | PostgreSQL             |
| ORM             | SQLAlchemy             |
| Migrations      | Alembic                |
| AI Providers    | Groq / OpenAI / Mock   |
| Embeddings      | FastEmbed              |
| Embedding Model | BAAI/bge-small-en-v1.5 |
| Retrieval       | Cosine Similarity      |
| AI Architecture | RAG + Multi-Agent      |
| Testing         | Pytest                 |
| Version Control | Git + GitHub           |

Project Structure

enterprise-ai-operating-system/
│
├── backend/
│   │
│   ├── main.py
│   │
│   ├── app/
│   │   │
│   │   ├── agents/
│   │   │   ├── agent_runner.py
│   │   │   └── providers/
│   │   │       ├── base.py
│   │   │       ├── factory.py
│   │   │       ├── groq.py
│   │   │       ├── mock.py
│   │   │       ├── openai.py
│   │   │       └── registry.py
│   │   │
│   │   ├── api/
│   │   │   └── v1/
│   │   │
│   │   ├── core/
│   │   │
│   │   ├── models/
│   │   │
│   │   ├── repositories/
│   │   │
│   │   ├── schemas/
│   │   │
│   │   ├── services/
│   │   │   ├── agent_selector.py
│   │   │   ├── execution_service.py
│   │   │   ├── embedding_service.py
│   │   │   ├── rag_service.py
│   │   │   └── retrieval_service.py
│   │   │
│   │   └── utils/
│   │
│   ├── alembic/
│   │   └── versions/
│   │
│   ├── storage/
│   │   └── documents/
│   │
│   └── tests/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── .env.example
├── .gitignore
├── ARCHITECTURE.md
├── PROJECT_PLAN.md
└── README.md

Local Development
Prerequisites

Before running the project, install:

Python 3.11+
Node.js
PostgreSQL
Git

1 A PostgreSQL database is required for the backend.

 
  Backend Configuration

  Create a local .env file using .env.example as the template.

  Example configuration structure:


  DATABASE_URL=your_postgresql_connection_string

  LLM_PROVIDER=groq

  GROQ_API_KEY=your_groq_api_key

  GROQ_MODEL=openai/gpt-oss-20b

  ENVIRONMENT=development
  
Never commit your real .env file or API keys to GitHub.



2 Backend Setup

  From the repository root:
  
  python -m venv venv
  
  Activate the environment:
   
  .\venv\Scripts\Activate.ps1
  
   Install the project's backend dependencies according to the dependency configuration      included in the repository.

  Set the Python path:

  $env:PYTHONPATH="backend"


  Run database migrations:
   
  alembic -c backend\alembic.ini upgrade head
 
  Start the backend:

  uvicorn backend.main:app --reload
   
  Backend:

   http://127.0.0.1:8000

  Swagger API documentation:

  http://127.0.0.1:8000/docs

3  Frontend Setup

   Open a second terminal.

   cd frontend
   
   Install dependencies:
   
    npm install

    Start the frontend:

   npm run dev

  Frontend:

  http://localhost:5173

4  Running Tests

   From the project root:

   $env:PYTHONPATH="backend"
   pytest -v

  The test suite covers important components including:

  Agent runner
  Agent selection
  API integration
  Execution service
  Provider factory
  Document chunking
  Document service
  RAG service
  Retrieval service

5  Database Migrations

  Alembic manages database schema changes.

  Create a migration:

  alembic -c backend\alembic.ini revision --autogenerate -m "migration message"

  Apply migrations:
  
  alembic -c backend\alembic.ini upgrade head


6 Security

The project follows environment-based configuration for sensitive credentials.

Never commit:

.env
API keys
Database passwords
Private credentials

The repository should contain safe configuration examples through .env.example.

 Engineering Principles

The project is designed around several engineering principles:

Modularity

AI providers, agents, services, repositories, and API layers are separated.

Extensibility

New agents and LLM providers can be added without redesigning the entire application.

Testability

Core business logic is separated into services that can be tested independently.

Persistence

Tasks, agents, executions, documents, and document chunks are persisted rather than existing only in memory.

Grounded AI

RAG retrieval provides relevant enterprise context before generating document-based answers.

Separation of Concerns

The application separates:

API
 ↓
Business Logic
 ↓
Data Access
 ↓
Database



Current Implementation
Implemented
FastAPI backend
React frontend
PostgreSQL persistence
SQLAlchemy ORM
Alembic migrations
Task CRUD
Agent CRUD
Capability-based agent selection
Multi-agent execution
Execution persistence
Execution retrieval
Retry handling
LLM provider abstraction
Mock provider
Groq provider
OpenAI provider architecture
Document upload
File validation
Document storage
TXT/PDF/DOCX extraction
Document chunking
Chunk overlap
FastEmbed embeddings
384-dimensional embeddings
PostgreSQL embedding persistence
Cosine similarity retrieval
RAG context construction
RAG prompting
Automated tests
Roadmap

The architecture is designed to support future improvements such as:

Authentication
Authorization
Role-based access control
Conversation management
Persistent AI chat sessions
Advanced agent planning
Agent-to-agent collaboration
Streaming LLM responses
Production vector databases
Background job processing
Observability
Metrics
Structured logging
Docker deployment
CI/CD
Cloud deployment
Production security hardening
What This Project Demonstrates

This project demonstrates practical experience with: 


Backend Engineering
        +
Database Engineering
        +
AI Engineering
        +
RAG Systems
        +
Multi-Agent Systems
        +
LLM Integration
        +
API Design
        +
Testing
        +
Frontend Integration



It is intended to demonstrate how AI capabilities can be integrated into a maintainable software system rather than implemented as an isolated chatbot.

Author

KavyaShree CV

AI / ML Engineer | Generative AI | RAG | Multi-Agent Systems | Data Science

License

This project is currently intended as a portfolio and learning project.

⭐ If you find this project interesting

Feel free to explore the architecture, API implementation, AI orchestration, and RAG pipeline.



  
   