import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
import sqlite3
import re

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "customers.db"
CHROMA_PATH = Path(__file__).resolve().parent.parent / "data" / "chroma_db"

# ══════════════════════════════════════════════════════════════════════════════
# TOOLS — defined directly (no MCP connection needed)
# ══════════════════════════════════════════════════════════════════════════════

@tool
def get_customer_profile(name: str) -> str:
    """Get a customer profile by name from the database."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT id, name, email, joined_date, tier FROM customers WHERE name LIKE ?",
            (f"%{name}%",)
        )
        row = cur.fetchone()
        conn.close()
        if not row:
            return f"No customer found with name '{name}'."
        return (
            f"Customer Profile:\n"
            f"- ID:     {row[0]}\n"
            f"- Name:   {row[1]}\n"
            f"- Email:  {row[2]}\n"
            f"- Joined: {row[3]}\n"
            f"- Tier:   {row[4]}"
        )
    except Exception as e:
        return f"Error: {e}"


@tool
def get_support_tickets(customer_name: str) -> str:
    """Get all support tickets for a customer by name."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """SELECT t.id, t.title, t.status, t.created_date
               FROM support_tickets t
               JOIN customers c ON t.customer_id = c.id
               WHERE c.name LIKE ?
               ORDER BY t.created_date DESC""",
            (f"%{customer_name}%",)
        )
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return f"No tickets found for '{customer_name}'."
        result = f"Tickets for {customer_name} ({len(rows)} total):\n\n"
        result += "| ID | Title | Status | Date |\n|---|---|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |\n"
        return result
    except Exception as e:
        return f"Error: {e}"


@tool
def list_open_tickets() -> str:
    """List all open and in-progress support tickets across all customers."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """SELECT t.id, c.name, t.title, t.status, t.created_date
               FROM support_tickets t
               JOIN customers c ON t.customer_id = c.id
               WHERE t.status IN ('Open', 'In Progress')
               ORDER BY t.created_date DESC"""
        )
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return "No open or in-progress tickets found."
        result = f"Open & In-Progress Tickets ({len(rows)} total):\n\n"
        result += "| ID | Customer | Title | Status | Date |\n|---|---|---|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |\n"
        return result
    except Exception as e:
        return f"Error: {e}"


@tool
def run_sql_query(query: str) -> str:
    """Run a read-only SQL SELECT query against the customer database."""
    try:
        if not query.strip().upper().startswith("SELECT"):
            return "Only SELECT queries are allowed."
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        conn.close()
        if not rows:
            return "Query returned no results."
        header = "| " + " | ".join(cols) + " |"
        sep    = "|" + "|".join(["---"] * len(cols)) + "|"
        body   = "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in rows)
        return f"{header}\n{sep}\n{body}\n\n({len(rows)} row(s))"
    except Exception as e:
        return f"SQL error: {e}"


@tool
def get_all_customers() -> str:
    """Get a list of all customers with their subscription tiers."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT id, name, email, joined_date, tier FROM customers ORDER BY name")
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return "No customers found."
        result = f"All Customers ({len(rows)} total):\n\n"
        result += "| ID | Name | Email | Joined | Tier |\n|---|---|---|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |\n"
        return result
    except Exception as e:
        return f"Error: {e}"


@tool
def get_subscription_pricing() -> str:
    """Get subscription pricing for all tiers."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT tier, monthly_price FROM subscription_pricing ORDER BY monthly_price")
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return "No pricing data found."
        result = "Subscription Pricing:\n\n"
        result += "| Tier | Monthly Price |\n|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | ${r[1]:.2f} |\n"
        return result
    except Exception as e:
        return f"Error: {e}"


@tool
def count_customers_by_tier() -> str:
    """Count the number of customers in each subscription tier."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT tier, COUNT(*) as count FROM customers GROUP BY tier ORDER BY count DESC"
        )
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return "No data found."
        result = "Customers by Tier:\n\n"
        result += "| Tier | Count |\n|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | {r[1]} |\n"
        return result
    except Exception as e:
        return f"Error: {e}"


@tool
def search_policy(query: str) -> str:
    """Search the uploaded policy documents (PDF) for relevant information."""
    try:
        from langchain_community.vectorstores import Chroma
        from langchain_community.embeddings import OllamaEmbeddings

        embeddings = OllamaEmbeddings(model="nomic-embed-text")
        vs = Chroma(
            persist_directory=str(CHROMA_PATH),
            embedding_function=embeddings,
            collection_name="policy_docs"
        )
        count = vs._collection.count()
        if count == 0:
            return "No policy documents ingested yet. Please upload a PDF in the sidebar first."

        docs = vs.similarity_search(query, k=4)
        if not docs:
            return "No relevant policy content found."

        results = "\n\n---\n\n".join([d.page_content for d in docs])
        return f"Policy information found:\n\n{results}"
    except Exception as e:
        return f"Error searching policy: {e}"


# ══════════════════════════════════════════════════════════════════════════════
# AGENTS
# ══════════════════════════════════════════════════════════════════════════════

llm = ChatOllama(model="qwen2.5:7b", temperature=0)

SQL_PROMPT = """You are a customer database assistant with access to SQL tools.

STRICT RULES:
1. ALWAYS call a tool to retrieve data — never answer from memory.
2. After receiving tool output, present ALL the data in your response.
3. Format results as a clean markdown table or bullet list.
4. NEVER say "I used the X function" or "I called X tool" — just show the results.
5. NEVER truncate data — show every row returned.
6. Do NOT ask follow-up questions — give a complete answer immediately.
7. For pricing questions, call get_subscription_pricing first."""

RAG_PROMPT = """You are a policy document assistant with access to a search tool.

STRICT RULES:
1. ALWAYS call search_policy first to find relevant information.
2. Base your answer ONLY on the content returned by the tool.
3. Quote specific policy text when answering.
4. NEVER say "I used the X function" — just answer the question directly.
5. Do NOT ask follow-up questions — give a complete answer immediately.
6. If the tool returns no results, say the document doesn't cover that topic."""

sql_tools = [
    get_customer_profile,
    get_support_tickets,
    list_open_tickets,
    run_sql_query,
    get_all_customers,
    get_subscription_pricing,
    count_customers_by_tier,
]

rag_tools = [search_policy]

sql_agent = create_react_agent(llm, sql_tools, prompt=SQL_PROMPT)
rag_agent = create_react_agent(llm, rag_tools, prompt=RAG_PROMPT)


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════

def route(question: str) -> str:
    """Route question to SQL or RAG agent based on keywords."""
    q = question.lower()
    rag_keywords = [
        "policy", "refund", "return", "shipping", "warranty", "cancel",
        "cancellation", "subscription terms", "privacy", "data", "terms",
        "according to", "document", "pdf", "what does", "guideline", "rule"
    ]
    if any(k in q for k in rag_keywords):
        return "rag"
    return "sql"


def clean_response(text: str) -> str:
    """Remove meta-commentary lines from agent responses."""
    lines = text.split("\n")
    filtered = [
        l for l in lines
        if not re.search(
            r"(I used the|I called|I invoked|tool call|function call|"
            r"let me know if|need more details|please let me know|"
            r"would you like me to|I can also try|feel free to ask)",
            l, re.IGNORECASE
        )
    ]
    return "\n".join(filtered).strip()


async def chat(user_input: str) -> str:
    """Main chat entry point — routes to SQL or RAG agent."""
    agent_type = route(user_input)
    agent = rag_agent if agent_type == "rag" else sql_agent

    try:
        result = await agent.ainvoke({"messages": [("human", user_input)]})
        raw = result["messages"][-1].content
        return clean_response(raw)
    except Exception as e:
        return f"Error: {e}"
