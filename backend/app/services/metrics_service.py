
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST


# Total HTTP requests, grouped by method, endpoint and status code.
HTTP_REQUESTS_TOTAL = Counter(
    "helix_http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status_code"],
)

# HTTP request duration in seconds.
HTTP_REQUEST_DURATION = Histogram(
    "helix_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)


def get_metrics():
    """Return metrics in Prometheus exposition format."""
    return generate_latest(), CONTENT_TYPE_LATEST
