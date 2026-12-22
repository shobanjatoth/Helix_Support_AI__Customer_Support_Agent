
from app.agents.graph import run_support_agent


print("\nEND-TO-END POLICY GRAPH TEST")
print("=" * 60)

result = run_support_agent(
    query="What compensation is available for delayed delivery?",
    user_id="",
    session_id="test-policy-session",
)

print("\nIntent:", result.get("intent"))
print("Provider:", result.get("provider"))
print("Model:", result.get("model"))
print("Retrieved chunks:", result.get("retrieved_chunks"))
print("Sources:", len(result.get("sources", [])))

print("\nASSISTANT RESPONSE")
print("=" * 60)
print(result.get("answer"))

assert result["intent"] == "policy_question"
assert result["provider"] == "groq"
assert result["retrieved_chunks"] > 0
assert len(result["sources"]) > 0
assert result["answer"]

print("\nEND-TO-END POLICY GRAPH TEST PASSED")
