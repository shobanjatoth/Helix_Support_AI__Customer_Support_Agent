
from app.agents.rag_node import rag_node


initial_state = {
    "query": "My order delivery is delayed. Can I receive compensation?",
    "user_id": "test-user",
    "session_id": "test-session",
}

result = rag_node(initial_state)

print("\nRAG NODE TEST")
print("=" * 60)

print("Retrieved chunks:", result["retrieved_chunks"])
print("Sources:", len(result["sources"]))
print("Error:", result["error"])

print("\nCONTEXT PREVIEW")
print("=" * 60)
print(result["context"][:1000])

assert result["retrieved_chunks"] > 0, "No chunks retrieved!"
assert len(result["sources"]) > 0, "No sources returned!"
assert not result["error"], result["error"]

print("\nRAG NODE TEST PASSED")
