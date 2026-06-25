import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

# 1. Ingest
from mcp_server.server import ingest_policy_pdf
result = ingest_policy_pdf("uploads/TechCorp_Support_Policy.pdf")
print("INGEST:", result)

# 2. Query directly
from mcp_server.server import search_policy
result = search_policy("refund policy")
print("SEARCH:", result)