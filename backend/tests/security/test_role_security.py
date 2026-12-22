
import uuid

from app.core.security import hash_password, create_access_token
from app.models.user import User


def create_test_user(db_session, role="customer"):
    user = User(
        email=f"{uuid.uuid4().hex}@example.com",
        password_hash=hash_password("TestPassword123!"),
        role=role,
        is_active=True,
        is_verified=True,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def authenticate(client, user):
    token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )
    client.cookies.set("access_token", token)

def test_customer_cannot_access_admin_agents(client, db_session):
    customer = create_test_user(db_session, role="customer")
    authenticate(client, customer)

    response = client.get("/api/v1/admin/agents")

    assert response.status_code == 403


def test_support_agent_cannot_access_admin_agents(client, db_session):
    agent = create_test_user(db_session, role="support_agent")
    authenticate(client, agent)

    response = client.get("/api/v1/admin/agents")

    assert response.status_code == 403


def test_admin_can_access_admin_agents(client, db_session):
    admin = create_test_user(db_session, role="admin")
    authenticate(client, admin)

    response = client.get("/api/v1/admin/agents")

    assert response.status_code == 200


def test_customer_cannot_create_product(client, db_session):
    customer = create_test_user(db_session, role="customer")
    authenticate(client, customer)

    response = client.post(
        "/api/v1/products",
        json={
            "sku": "SEC-TEST-001",
            "name": "Security Test Product",
            "price": "100.00",
            "stock_quantity": 10,
        },
    )

    assert response.status_code == 403


def test_support_agent_cannot_create_product(client, db_session):
    agent = create_test_user(db_session, role="support_agent")
    authenticate(client, agent)

    response = client.post(
        "/api/v1/products",
        json={
            "sku": "SEC-TEST-002",
            "name": "Security Test Product",
            "price": "100.00",
            "stock_quantity": 10,
        },
    )

    assert response.status_code == 403


def test_admin_can_create_product(client, db_session):
    admin = create_test_user(db_session, role="admin")
    authenticate(client, admin)

    response = client.post(
        "/api/v1/products",
        json={
            "sku": "SEC-TEST-003",
            "name": "Security Test Product",
            "price": "100.00",
            "stock_quantity": 10,
        },
    )

    assert response.status_code == 201
