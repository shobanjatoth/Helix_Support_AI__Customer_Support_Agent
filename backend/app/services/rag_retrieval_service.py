


import time
from contextlib import nullcontext

from pinecone import EmbedQuery

from app.services.observability import get_langfuse_client
from app.services.pinecone_service import (
    get_policy_index,
    POLICY_NAMESPACE,
)


def retrieve_policy_chunks(
    query: str,
    top_k: int = 5,
) -> list[dict]:
    """Retrieve relevant policy chunks from Pinecone with tracing."""

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20.")

    langfuse = get_langfuse_client()

    observation_context = (
        langfuse.start_as_current_observation(
            as_type="span",
            name="pinecone-retrieval",
            input={"top_k": top_k},
            metadata={"namespace": POLICY_NAMESPACE},
        )
        if langfuse
        else nullcontext(None)
    )

    start_time = time.perf_counter()

    with observation_context as observation:
        try:
            index = get_policy_index()

            response = index.documents.search(
                namespace=POLICY_NAMESPACE,
                top_k=top_k,
                score_by=[
                    EmbedQuery(
                        field="chunk_text",
                        query=query.strip(),
                    )
                ],
                include_fields=[
                    "chunk_text",
                    "title",
                    "source",
                    "page",
                    "chunk_index",
                    "document_type",
                ],
            )

            results = []

            for match in response.matches:
                results.append(
                    {
                        "id": match.id,
                        "score": match.score,
                        "text": match.get("chunk_text"),
                        "title": match.get("title"),
                        "source": match.get("source"),
                        "page": match.get("page"),
                        "chunk_index": match.get("chunk_index"),
                        "document_type": match.get("document_type"),
                    }
                )

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            if observation:
                observation.update(
                    output={
                        "retrieved_chunks": len(results),
                        "duration_ms": round(duration_ms, 2),
                    }
                )

            return results

        except Exception as exc:
            if observation:
                observation.update(
                    level="ERROR",
                    status_message=type(exc).__name__,
                )
            raise


if __name__ == "__main__":
    question = (
        "My order delivery is delayed. "
        "Can I receive compensation?"
    )

    chunks = retrieve_policy_chunks(question, top_k=5)

    print("\nQuestion:", question)
    print("Retrieved chunks:", len(chunks))

    for number, chunk in enumerate(chunks, start=1):
        print("\n" + "=" * 70)
        print(f"Result {number}")
        print("Score:", chunk["score"])
        print("Title:", chunk["title"])
        print("Source:", chunk["source"])
        print("Page:", chunk["page"])
        print("Text:", chunk["text"])

