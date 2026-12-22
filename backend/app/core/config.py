

# from pathlib import Path
# from pydantic_settings import BaseSettings, SettingsConfigDict


# class Settings(BaseSettings):
#     APP_NAME: str = "Helix Support AI"
#     DEBUG: bool = False

#     DATABASE_URL: str

#     SECRET_KEY: str
#     ALGORITHM: str = "HS256"

#     ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
#     REFRESH_TOKEN_EXPIRE_DAYS: int = 7

#     FRONTEND_ORIGIN: str = "http://localhost:5173"

#     COOKIE_SECURE: bool = False
#     COOKIE_SAMESITE: str = "lax"
    
#         # Pinecone
#     PINECONE_API_KEY: str
#     PINECONE_INDEX_NAME: str = "helix-support-policies"
#     PINECONE_INDEX_HOST: str = (
#         "https://helix-support-policies-2ghk7m7.svc.aped-4627-b74a.pinecone.io"
#     )
    
    
#     model_config = SettingsConfigDict(
#     env_file=Path(__file__).resolve().parents[2] / ".env",
#     env_file_encoding="utf-8",
#     extra="ignore",
# )

#     GROQ_API_KEY: str
#     GROQ_MODEL: str = "openai/gpt-oss-120b"

#     GEMINI_API_KEY: str
#     GEMINI_MODEL: str = "gemini-3.8-flash"

# settings = Settings()



from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Helix Support AI"
    DEBUG: bool = False

    DATABASE_URL: str

    SECRET_KEY: str
    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    FRONTEND_ORIGIN: str = "http://localhost:5173"

    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    # Pinecone
    PINECONE_API_KEY: str
    PINECONE_INDEX_NAME: str = "helix-support-policies"
    PINECONE_INDEX_HOST: str = (
        "https://helix-support-policies-2ghk7m7.svc.aped-4627-b74a.pinecone.io"
    )

    # Groq
    GROQ_API_KEY: str
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Gemini
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-3.8-flash"

    # Langfuse observability
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_BASE_URL: str = "https://cloud.langfuse.com"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()


























































# dhZWUPrmdV5wB17SEn_G_802lHmJojlJDDaTOYS_XKknbcWwxz3DXFG9nyu1YAdh

