
# from functools import lru_cache

# from pinecone import Pinecone

# from app.core.config import settings


# POLICY_NAMESPACE = "helix-policies"


# @lru_cache(maxsize=1)
# def get_pinecone_client() -> Pinecone:
#     """Create and reuse the Pinecone client."""
#     return Pinecone(api_key=settings.PINECONE_API_KEY)


# @lru_cache(maxsize=1)
# def get_policy_index():
#     """Return the Helix policy document index."""
#     client = get_pinecone_client()
#     return client.index(settings.PINECONE_INDEX_NAME)















from functools import lru_cache

from pinecone import Pinecone

from app.core.config import settings


POLICY_NAMESPACE = "helix-policies"


@lru_cache(maxsize=1)
def get_pinecone_client() -> Pinecone:
    """Create and reuse the Pinecone client."""
    return Pinecone(
        api_key=settings.PINECONE_API_KEY,
    )


@lru_cache(maxsize=1)
def get_policy_index():
    """Return the Helix policy index using its configured host."""
    client = get_pinecone_client()

    return client.Index(
        host=settings.PINECONE_INDEX_HOST,
    )
