
# import time

# from langfuse import Langfuse

# from app.core.config import settings
# from app.services.rag_reranking_service import rerank_policy_chunks


# def run_policy_rag(
#     query: str,
#     retrieve_k: int = 10,
#     rerank_k: int = 5,
# ) -> dict:
#     """Run retrieval, reranking and context preparation with tracing."""

#     if not query or not query.strip():
#         raise ValueError("Question cannot be empty.")

#     langfuse = None
#     observation = None

#     if settings.LANGFUSE_PUBLIC_KEY and settings.LANGFUSE_SECRET_KEY:
#         langfuse = Langfuse(
#             public_key=settings.LANGFUSE_PUBLIC_KEY,
#             secret_key=settings.LANGFUSE_SECRET_KEY,
#             base_url=settings.LANGFUSE_BASE_URL,
#         )

#         observation = langfuse.start_observation(
#             as_type="span",
#             name="rag-context-preparation",
#             input={
#                 "retrieve_k": retrieve_k,
#                 "rerank_k": rerank_k,
#             },
#         )

#     start_time = time.perf_counter()

#     try:
#         chunks = rerank_policy_chunks(
#             query=query,
#             retrieve_k=retrieve_k,
#             rerank_k=rerank_k,
#         )

#         if not chunks:
#             result = {
#                 "query": query,
#                 "context": "",
#                 "sources": [],
#                 "retrieved_chunks": 0,
#             }

#             if observation:
#                 observation.update(
#                     output={
#                         "context_available": False,
#                         "source_count": 0,
#                     }
#                 )

#             return result

#         context_parts = []
#         sources = []

#         for number, chunk in enumerate(chunks, start=1):
#             context_parts.append(
#                 f"""
# Source {number}
# Document: {chunk['title']}
# File: {chunk['source']}
# Page: {chunk['page']}

# Content:
# {chunk['text']}
# """.strip()
#             )

#             sources.append(
#                 {
#                     "title": chunk["title"],
#                     "source": chunk["source"],
#                     "page": chunk["page"],
#                     "rerank_score": chunk["rerank_score"],
#                 }
#             )

#         context = "\n\n---\n\n".join(context_parts)

#         result = {
#             "query": query,
#             "context": context,
#             "sources": sources,
#             "retrieved_chunks": len(chunks),
#         }

#         duration_ms = (time.perf_counter() - start_time) * 1000

#         if observation:
#             observation.update(
#                 output={
#                     "context_available": bool(context),
#                     "source_count": len(sources),
#                     "retrieved_chunks": len(chunks),
#                     "context_length": len(context),
#                     "duration_ms": round(duration_ms, 2),
#                 }
#             )

#         return result

#     except Exception as exc:
#         if observation:
#             observation.update(
#                 level="ERROR",
#                 status_message=type(exc).__name__,
#             )
#         raise

#     finally:
#         if observation:
#             observation.end()
#             langfuse.flush()


# if __name__ == "__main__":
#     question = (
#         "My order delivery is delayed. "
#         "Can I receive compensation?"
#     )

#     result = run_policy_rag(question)

#     print("\nQuestion:", result["query"])
#     print("Retrieved chunks:", result["retrieved_chunks"])
#     print("Context length:", len(result["context"]))
#     print("Sources:", len(result["sources"]))

#     print("\nRAG context:")
#     print(result["context"])

















import time
from contextlib import nullcontext

from app.services.observability import get_langfuse_client
from app.services.rag_reranking_service import rerank_policy_chunks


def run_policy_rag(
    query: str,
    retrieve_k: int = 10,
    rerank_k: int = 5,
) -> dict:
    """Run policy retrieval, reranking and context preparation."""

    if not query or not query.strip():
        raise ValueError("Question cannot be empty.")

    langfuse = get_langfuse_client()

    observation_context = (
        langfuse.start_as_current_observation(
            as_type="span",
            name="rag-context-preparation",
            input={
                "retrieve_k": retrieve_k,
                "rerank_k": rerank_k,
            },
        )
        if langfuse
        else nullcontext(None)
    )

    start_time = time.perf_counter()

    with observation_context as observation:
        try:
            chunks = rerank_policy_chunks(
                query=query,
                retrieve_k=retrieve_k,
                rerank_k=rerank_k,
            )

            if not chunks:
                result = {
                    "query": query,
                    "context": "",
                    "sources": [],
                    "retrieved_chunks": 0,
                }

                if observation:
                    observation.update(
                        output={
                            "context_available": False,
                            "source_count": 0,
                        }
                    )

                return result

            context_parts = []
            sources = []

            for number, chunk in enumerate(chunks, start=1):
                context_parts.append(
                    f"""
Source {number}
Document: {chunk['title']}
File: {chunk['source']}
Page: {chunk['page']}

Content:
{chunk['text']}
""".strip()
                )

                sources.append(
                    {
                        "title": chunk["title"],
                        "source": chunk["source"],
                        "page": chunk["page"],
                        "rerank_score": chunk["rerank_score"],
                    }
                )

            context = "\n\n---\n\n".join(context_parts)

            result = {
                "query": query,
                "context": context,
                "sources": sources,
                "retrieved_chunks": len(chunks),
            }

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            if observation:
                observation.update(
                    output={
                        "context_available": bool(context),
                        "source_count": len(sources),
                        "retrieved_chunks": len(chunks),
                        "context_length": len(context),
                        "duration_ms": round(duration_ms, 2),
                    }
                )

            return result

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

    result = run_policy_rag(question)

    print("\nQuestion:", result["query"])
    print("Retrieved chunks:", result["retrieved_chunks"])
    print("Context length:", len(result["context"]))
    print("Sources:", len(result["sources"]))

    print("\nRAG context:")
    print(result["context"])
