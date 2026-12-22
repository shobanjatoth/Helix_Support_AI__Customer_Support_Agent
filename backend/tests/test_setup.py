from sqlalchemy import inspect


def test_all_model_tables_created(test_engine):
    inspector = inspect(test_engine)
    tables = inspector.get_table_names()

    expected_tables = {
        "users",
        "customer_profiles",
        "refresh_tokens",
        "products",
        "orders",
        "order_items",
        "shipments",
        "shipment_events",
        "refunds",
        "chat_sessions",
        "chat_messages",
        "tickets",
        "ticket_messages",
    }

    assert expected_tables.issubset(set(tables))


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
