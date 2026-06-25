import sqlite3
import os
from pathlib import Path
from fastmcp import FastMCP

DB_PATH = Path(__file__).parent.parent / "data" / "customers.db"
CHROMA_PATH = Path(__file__).parent.parent / "data" / "chroma_db"

mcp = FastMCP("support-system")


# ══════════════════════════════════════════════════════════════════════════════
# RAG TOOLS
# ══════════════════════════════════════════════════════════════════════════════

def get_vectorstore():
    from langchain_community.vectorstores import Chroma
    from langchain_community.embeddings import OllamaEmbeddings
    embeddings = OllamaEmbeddings(model="nomic-embed-text")
    return Chroma(
        persist_directory=str(CHROMA_PATH),
        embedding_function=embeddings,
        collection_name="policy_docs"
    )


@mcp.tool()
def ingest_policy_pdf(file_path: str) -> str:
    """Ingest a PDF policy document into the vector store."""
    try:
        from langchain_community.document_loaders import PyPDFLoader
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from langchain_community.vectorstores import Chroma
        from langchain_community.embeddings import OllamaEmbeddings

        loader = PyPDFLoader(file_path)
        docs = loader.load()
        print(f"[RAG] Loaded {len(docs)} pages from {file_path}")

        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = splitter.split_documents(docs)
        print(f"[RAG] Split into {len(chunks)} chunks")

        embeddings = OllamaEmbeddings(model="nomic-embed-text")
        CHROMA_PATH.mkdir(parents=True, exist_ok=True)

        vectorstore = Chroma.from_documents(
            documents=chunks,
            embedding=embeddings,
            persist_directory=str(CHROMA_PATH),
            collection_name="policy_docs"
        )
        print(f"[RAG] Stored {len(chunks)} chunks in ChromaDB")
        return f"Successfully ingested {len(chunks)} chunks from {Path(file_path).name}"
    except Exception as e:
        print(f"[RAG ERROR] {e}")
        return f"Error ingesting PDF: {e}"


@mcp.tool()
def search_policy(query: str) -> str:
    """Search policy documents for relevant information."""
    try:
        vs = get_vectorstore()
        count = vs._collection.count()
        print(f"[RAG] Collection has {count} documents")
        if count == 0:
            return "No policy documents have been ingested yet. Please upload a PDF first."

        docs = vs.similarity_search(query, k=4)
        if not docs:
            return "No relevant policy information found for your query."

        results = "\n\n---\n\n".join([d.page_content for d in docs])
        print(f"[RAG] Found {len(docs)} relevant chunks")
        return f"Relevant policy information:\n\n{results}"
    except Exception as e:
        print(f"[RAG SEARCH ERROR] {e}")
        return f"Error searching policy: {e}"


# ══════════════════════════════════════════════════════════════════════════════
# SQL TOOLS
# ══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
def get_customer_profile(name: str) -> str:
    """Get a customer profile by name."""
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
            f"- ID:          {row[0]}\n"
            f"- Name:        {row[1]}\n"
            f"- Email:       {row[2]}\n"
            f"- Joined:      {row[3]}\n"
            f"- Tier:        {row[4]}"
        )
    except Exception as e:
        return f"Error fetching customer: {e}"


@mcp.tool()
def get_support_tickets(customer_name: str) -> str:
    """Get all support tickets for a customer by name."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """SELECT t.id, t.title, t.description, t.status, t.created_date
               FROM support_tickets t
               JOIN customers c ON t.customer_id = c.id
               WHERE c.name LIKE ?
               ORDER BY t.created_date DESC""",
            (f"%{customer_name}%",)
        )
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return f"No tickets found for customer '{customer_name}'."
        result = f"Support Tickets for {customer_name}:\n\n"
        result += "| ID | Title | Status | Date |\n|---|---|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | {r[1]} | {r[3]} | {r[4]} |\n"
        result += f"\nTotal: {len(rows)} ticket(s)"
        return result
    except Exception as e:
        return f"Error fetching tickets: {e}"


@mcp.tool()
def list_open_tickets() -> str:
    """List all open and in-progress support tickets."""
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
        return f"Error fetching tickets: {e}"


@mcp.tool()
def run_sql_query(query: str) -> str:
    """Run a read-only SQL SELECT query against the customer database."""
    try:
        q = query.strip().upper()
        if not q.startswith("SELECT"):
            return "Error: Only SELECT queries are allowed."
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


@mcp.tool()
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
        return f"Error fetching customers: {e}"


@mcp.tool()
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
        return f"Error fetching pricing: {e}"


@mcp.tool()
def count_customers_by_tier() -> str:
    """Count the number of customers in each subscription tier."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """SELECT tier, COUNT(*) as count
               FROM customers
               GROUP BY tier
               ORDER BY count DESC"""
        )
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return "No customer data found."
        result = "Customers by Tier:\n\n"
        result += "| Tier | Count |\n|---|---|\n"
        for r in rows:
            result += f"| {r[0]} | {r[1]} |\n"
        return result
    except Exception as e:
        return f"Error counting customers: {e}"


# ══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("[MCP] Starting SupportAI MCP Server...")
    print(f"[MCP] Database: {DB_PATH}")
    print(f"[MCP] ChromaDB: {CHROMA_PATH}")
    mcp.run()