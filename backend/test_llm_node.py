
from app.agents.rag_node import rag_node
from app.agents.llm_node import llm_node


query = "My order delivery is delayed. Can I receive compensation?"

initial_state = {
    "query": query,
    "user_id": "test-user",
    "session_id": "test-session",
}

# Step 1: Retrieve policy context.
rag_result = rag_node(initial_state)

if rag_result.get("error"):
    raise RuntimeError(rag_result["error"])

# Step 2: Generate the AI response.
llm_input = {
    **initial_state,
    **rag_result,
}

llm_result = llm_node(llm_input)

print("\nLLM NODE TEST")
print("=" * 60)

print("Provider:", llm_result["provider"])
print("Model:", llm_result["model"])
print("Retrieved sources:", len(llm_result["sources"]))

print("\nASSISTANT RESPONSE")
print("=" * 60)

print(llm_result["answer"])

print("\nERROR:", llm_result["error"])

assert llm_result["answer"], "No assistant response generated!"
assert llm_result["provider"], "No LLM provider returned!"
assert not llm_result["error"], llm_result["error"]

print("\nLLM NODE TEST PASSED")
