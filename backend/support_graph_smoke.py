
from app.agents.graph import run_support_agent


query = "My order delivery is delayed. Can I receive compensation?"

result = run_support_agent(
    query=query,
    user_id="test-user",
    session_id="test-session",
)

print("\nHELIX SUPPORT AI - LANGGRAPH TEST")
print("=" * 60)

print("Query:", result["query"])
print("Provider:", result.get("provider"))
print("Model:", result.get("model"))
print("Retrieved chunks:", result.get("retrieved_chunks"))
print("Sources:", len(result.get("sources", [])))

print("\nASSISTANT RESPONSE")
print("=" * 60)
print(result.get("answer"))

print("\nERROR:", result.get("error", ""))

assert result.get("answer"), "No answer generated!"
assert result.get("provider"), "No LLM provider returned!"
assert result.get("retrieved_chunks", 0) > 0, "No policy chunks retrieved!"
assert not result.get("error"), result.get("error")

print("\nLANGGRAPH TEST PASSED")
