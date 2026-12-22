
from sqlalchemy import select

from app.agents.graph import run_support_agent
from app.core.database import SessionLocal
from app.models.user import User


def get_user_id(email: str):
    db = SessionLocal()
    try:
        user = db.scalar(
            select(User).where(User.email == email)
        )
        if not user:
            raise RuntimeError(f"User not found: {email}")

        return str(user.id)
    finally:
        db.close()


print("\nEND-TO-END ORDER GRAPH TEST")
print("=" * 60)

# Test 1: Correct customer accessing their own order
ananya_id = get_user_id("ananya.sharma@example.com")

result = run_support_agent(
    query="Show HELIX-ORD-0001 details",
    user_id=ananya_id,
    session_id="test-session-001",
)

print("\nCUSTOMER ORDER LOOKUP")
print("Intent:", result.get("intent"))
print("Order found:", result.get("order_found"))
print("Lookup status:", result.get("order_lookup_status"))
print("\nAssistant response:")
print(result.get("answer"))

assert result["intent"] == "order_lookup"
assert result["order_found"] is True
assert "HELIX-ORD-0001" in result["answer"]
assert "Laptop Stand" in result["answer"]

# Test 2: Another customer attempting to access that order
arjun_id = get_user_id("arjun.reddy@example.com")

result = run_support_agent(
    query="Show HELIX-ORD-0001 details",
    user_id=arjun_id,
    session_id="test-session-002",
)

print("\nUNAUTHORIZED ORDER ACCESS TEST")
print("Order found:", result.get("order_found"))
print("Lookup status:", result.get("order_lookup_status"))
print("Assistant response:", result.get("answer"))

assert result["order_found"] is False
assert "couldn't find" in result["answer"].lower()

print("\nEND-TO-END ORDER GRAPH TEST PASSED")
