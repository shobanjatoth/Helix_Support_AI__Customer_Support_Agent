



import time
from contextlib import nullcontext
from functools import lru_cache

from flashrank import Ranker, RerankRequest

from app.services.observability import get_langfuse_client
from app.services.rag_retrieval_service import retrieve_policy_chunks


@lru_cache(maxsize=1)
def get_ranker():
    """Load and reuse the FlashRank model."""
    return Ranker(
        model_name="ms-marco-MiniLM-L-12-v2"
    )


def rerank_policy_chunks(
    query: str,
    retrieve_k: int = 10,
    rerank_k: int = 5,
) -> list[dict]:
    """Retrieve policy chunks and rerank them with FlashRank."""

    if not 1 <= rerank_k <= retrieve_k <= 20:
        raise ValueError(
            "Use 1 <= rerank_k <= retrieve_k <= 20."
        )

    langfuse = get_langfuse_client()

    observation_context = (
        langfuse.start_as_current_observation(
            as_type="span",
            name="flashrank-reranking",
            input={
                "retrieve_k": retrieve_k,
                "rerank_k": rerank_k,
            },
            metadata={
                "model": "ms-marco-MiniLM-L-12-v2",
            },
        )
        if langfuse
        else nullcontext(None)
    )

    start_time = time.perf_counter()

    with observation_context as observation:
        try:
            chunks = retrieve_policy_chunks(
                query=query,
                top_k=retrieve_k,
            )

            if not chunks:
                if observation:
                    observation.update(
                        output={"reranked_chunks": 0}
                    )
                return []

            passages = [
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "meta": {
                        "title": chunk["title"],
                        "source": chunk["source"],
                        "page": chunk["page"],
                        "chunk_index": chunk["chunk_index"],
                        "pinecone_score": chunk["score"],
                    },
                }
                for chunk in chunks
            ]

            request = RerankRequest(
                query=query,
                passages=passages,
            )

            reranked = get_ranker().rerank(request)

            results = []

            for item in reranked[:rerank_k]:
                results.append(
                    {
                        "id": item["id"],
                        "rerank_score": item["score"],
                        "pinecone_score": item["meta"]["pinecone_score"],
                        "text": item["text"],
                        "title": item["meta"]["title"],
                        "source": item["meta"]["source"],
                        "page": item["meta"]["page"],
                        "chunk_index": item["meta"]["chunk_index"],
                    }
                )

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            if observation:
                observation.update(
                    output={
                        "retrieved_chunks": len(chunks),
                        "reranked_chunks": len(results),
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

    results = rerank_policy_chunks(
        query=question,
        retrieve_k=10,
        rerank_k=5,
    )

    print("\nQuestion:", question)
    print("Reranked chunks:", len(results))

    for number, chunk in enumerate(results, start=1):
        print("\n" + "=" * 70)
        print(f"Result {number}")
        print("Rerank score:", chunk["rerank_score"])
        print("Pinecone score:", chunk["pinecone_score"])
        print("Title:", chunk["title"])
        print("Source:", chunk["source"])
        print("Page:", chunk["page"])
        print("Text:", chunk["text"])
