# SupportAI — Customer Support Intelligence Agent

An AI-powered customer support system that answers questions about customers, tickets, and company policies using a local LLM, RAG pipeline, and SQL database — all running **100% offline** on your machine.

![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=flat&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-ff4b4b?style=flat&logo=streamlit&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-1a1a2e?style=flat)
![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-black?style=flat)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange?style=flat)

---

## Overview

SupportAI is a multi-agent AI system that combines two specialized agents:

- **RAG Agent** — answers questions about company policies by searching uploaded PDF documents
- **SQL Agent** — queries a SQLite customer database to answer questions about customers, tickets, and pricing

A smart router automatically sends each question to the right agent based on the query type.

---

## Features

- **PDF Policy Q&A** — upload any policy document and ask questions about it
- **Customer Database Queries** — look up customer profiles, subscription tiers, and support tickets
- **Ticket Management** — view open, in-progress, and resolved tickets
- **Subscription Pricing** — query pricing tiers and calculate costs
- **Fully Local** — no API keys, no internet required after setup
- **Dark-themed UI** — clean Streamlit interface with custom CSS

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              Streamlit UI (app.py)           │
└───────────────────┬─────────────────────────┘
                    │
          ┌─────────▼──────────┐
          │   Smart Router      │  keyword-based routing
          └──────┬──────┬──────┘
                 │      │
        ┌────────▼─┐  ┌─▼────────┐
        │ RAG Agent│  │SQL Agent │
        └────────┬─┘  └─┬────────┘
                 │       │
        ┌────────▼─┐  ┌─▼────────┐
        │ ChromaDB │  │ SQLite   │
        │ (PDF     │  │(Customer │
        │  chunks) │  │  DB)     │
        └──────────┘  └──────────┘
                 │       │
        ┌────────▼───────▼────────┐
        │  Ollama (qwen2.5:7b)    │
        │  nomic-embed-text       │
        └─────────────────────────┘
```

---

## Tech Stack

| Component | Technology |
|---|---|
| LLM | Ollama — `qwen2.5:7b` |
| Embeddings | Ollama — `nomic-embed-text` |
| Agent Orchestration | LangGraph + LangChain |
| Vector Store | ChromaDB |
| Relational DB | SQLite |
| UI | Streamlit |
| PDF Loader | LangChain PyPDFLoader |
| Text Splitter | langchain-text-splitters |

---

## Project Structure

```
customer_support_agent/
├── agents/
│   └── graph.py              # LangGraph agents, tools, router
├── data/
│   ├── seed_db.py            # Seeds SQLite with sample data
│   └── customers.db          # SQLite database (auto-generated)
├── mcp_server/
│   └── server.py             # MCP tools (PDF ingest functions)
├── ui/
│   └── app.py                # Streamlit frontend
├── uploads/                  # PDF uploads (auto-created)
├── requirements.txt
└── README.md
```

---

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.ai) installed and running

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/DAXITK/customer_support_agent.git
cd customer_support_agent
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Pull the required Ollama models

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

### 4. Seed the database

```bash
python data/seed_db.py
```

---

## Running the App

```bash
streamlit run ui/app.py
```

Open your browser at **http://localhost:8501**

---

## Usage

### Asking about policies (RAG)
1. Click **"Choose PDF files"** in the sidebar
2. Upload your policy document (PDF)
3. Wait for the green **"Ingested"** confirmation
4. Ask questions like:
   - *"What is the refund policy?"*
   - *"How long does shipping take?"*
   - *"What are the cancellation terms?"*

### Asking about customers (SQL)
No setup needed — the database is pre-seeded. Try:
- *"Give me an overview of Ema's profile and tickets"*
- *"Show all open and in-progress tickets"*
- *"How many Premium customers do we have?"*
- *"What is Priya Sharma's subscription tier?"*
- *"What would be the cost of 5 Premium subscriptions?"*

---

## Sample Data

The seeded database includes:

**8 customers** across 3 tiers:

| Tier | Price | Count |
|---|---|---|
| Basic | $9.99/mo | 2 |
| Standard | $29.99/mo | 3 |
| Premium | $79.99/mo | 3 |

**14 support tickets** with statuses: Open, In Progress, Resolved, Closed

---

## Requirements

```
streamlit
langchain
langchain-community
langchain-ollama
langchain-text-splitters
langgraph
chromadb
pypdf
fastmcp
```

---

## Troubleshooting

**`No module named 'langchain.text_splitter'`**
```bash
pip install langchain-text-splitters
```

**`cannot import name 'ChatOllama' from 'langchain_community'`**
```bash
pip install langchain-ollama
```

**RAG returns no results after uploading PDF**
```bash
# Make sure nomic-embed-text is pulled
ollama pull nomic-embed-text

# Delete and recreate the vector store
rm -rf data/chroma_db
# Then re-upload the PDF in the sidebar
```

**`Event loop is closed` error**
The `run_async()` helper in `ui/app.py` handles Windows event loop issues automatically. Make sure you are using the latest version of `app.py`.

---

## Author

Built by [@DAXITK](https://github.com/DAXITK)
