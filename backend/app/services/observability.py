
from functools import lru_cache

from langfuse import Langfuse

from app.core.config import settings


@lru_cache(maxsize=1)
def get_langfuse_client() -> Langfuse | None:
    """Return one shared Langfuse client for the application."""

    if not (
        settings.LANGFUSE_PUBLIC_KEY
        and settings.LANGFUSE_SECRET_KEY
    ):
        return None

    return Langfuse(
        public_key=settings.LANGFUSE_PUBLIC_KEY,
        secret_key=settings.LANGFUSE_SECRET_KEY,
        base_url=settings.LANGFUSE_BASE_URL,
    )
