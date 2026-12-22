from app.api.v1.tickets import router as tickets_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.products import router as products_router
from app.api.v1.chat import router as chat_router
from app.core.config import settings
from app.api.v1.auth import router as auth_router
from app.api.v1.customers import router as customers_router
from app.api.v1.admin import router as admin_router
from app.api.v1.refunds import router as refunds_router
from app.api.v1.orders import router as orders_router






from time import perf_counter
from fastapi import Request, Response
from app.services.metrics_service import (
    HTTP_REQUESTS_TOTAL,
    HTTP_REQUEST_DURATION,
    get_metrics,
)






app = FastAPI(
    title=settings.APP_NAME,
    description="Full-Stack Agentic AI Customer Support Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)


app.include_router(
    auth_router,
    prefix="/api/v1",
)

app.include_router(
    customers_router,
    prefix="/api/v1",
)
app.include_router(
    products_router,
    prefix="/api/v1",
)


app.include_router(
    chat_router,
    prefix="/api/v1",
)

app.include_router(
    tickets_router,
    prefix="/api/v1",
)


app.include_router(
    admin_router,
    prefix="/api/v1",
)



app.include_router(
    refunds_router,
    prefix="/api/v1",
)


app.include_router(
    orders_router,
    prefix="/api/v1",
)





@app.get("/")
async def root():
    return {
        "application": settings.APP_NAME,
        "status": "running",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "database": "configured",
    }








@app.middleware("http")
async def monitor_api_requests(request: Request, call_next):
    # Avoid counting Prometheus scraping requests.
    if request.url.path == "/metrics":
        return await call_next(request)

    start_time = perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        duration = perf_counter() - start_time

        route = request.scope.get("route")
        endpoint = route.path if route else "unmatched"

        HTTP_REQUESTS_TOTAL.labels(
            method=request.method,
            endpoint=endpoint,
            status_code=str(status_code),
        ).inc()

        HTTP_REQUEST_DURATION.labels(
            method=request.method,
            endpoint=endpoint,
        ).observe(duration)


@app.get("/metrics", include_in_schema=False)
async def prometheus_metrics():
    content, content_type = get_metrics()

    return Response(
        content=content,
        media_type=content_type,
    )