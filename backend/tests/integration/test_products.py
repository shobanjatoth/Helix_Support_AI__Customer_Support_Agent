
import uuid

from app.core.security import create_access_token, hash_password
from app.models.product import Product
from app.models.user import User


BASE_URL = "/api/v1/products"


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


def product_payload(**overrides):
    payload = {
        "sku": f"TEST-{uuid.uuid4().hex[:8].upper()}",
        "name": "Wireless Headphones",
        "description": "Bluetooth wireless headphones",
        "category": "Electronics",
        "brand": "Helix",
        "price": "1499.00",
        "stock_quantity": 25,
    }

    payload.update(overrides)
    return payload


def create_product(db_session, **overrides):
    """Insert a product directly into the test database."""
    product = Product(**product_payload(**overrides))

    db_session.add(product)
    db_session.commit()
    db_session.refresh(product)

    return {
        "id": str(product.id),
        "sku": product.sku,
        "name": product.name,
        "price": str(product.price),
        "stock_quantity": product.stock_quantity,
        "is_active": product.is_active,
        "category": product.category,
    }


# --------------------------------------------------
# Product creation
# --------------------------------------------------

def test_admin_can_create_product(client, db_session):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    payload = product_payload()

    response = client.post(BASE_URL, json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["sku"] == payload["sku"]
    assert data["name"] == payload["name"]
    assert data["price"] == "1499.00"
    assert data["stock_quantity"] == 25
    assert data["is_active"] is True


def test_customer_cannot_create_product(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.post(
        BASE_URL,
        json=product_payload(),
    )

    assert response.status_code == 403


def test_duplicate_sku_creation_returns_conflict(
    client,
    db_session,
):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    payload = product_payload()

    first = client.post(BASE_URL, json=payload)
    second = client.post(BASE_URL, json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_invalid_product_data_returns_422(client, db_session):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    payload = product_payload(price="-100")

    response = client.post(BASE_URL, json=payload)

    assert response.status_code == 422


# --------------------------------------------------
# Product listing
# --------------------------------------------------

def test_unauthenticated_user_cannot_list_products(client):
    response = client.get(BASE_URL)

    assert response.status_code == 401


def test_authenticated_customer_can_list_products(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    create_product(db_session)

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert len(response.json()) == 1




def test_product_search_by_name(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    create_product(
        db_session,
        name="Wireless Headphones",
        description="Bluetooth audio device",
    )

    create_product(
        db_session,
        name="Gaming Keyboard",
        description="Mechanical typing device",
    )

    response = client.get(
        BASE_URL,
        params={"search": "headphones"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Wireless Headphones"



def test_product_filter_by_category(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    create_product(db_session, category="Electronics")
    create_product(db_session, category="Furniture")

    response = client.get(
        BASE_URL,
        params={"category": "Electronics"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["category"] == "Electronics"


def test_product_pagination(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    create_product(db_session)
    create_product(db_session)
    create_product(db_session)

    response = client.get(
        BASE_URL,
        params={"skip": 1, "limit": 1},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_inactive_products_are_hidden_by_default(
    client,
    db_session,
):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    product = create_product(db_session)

    db_product = db_session.get(
        Product,
        uuid.UUID(product["id"]),
    )
    db_product.is_active = False
    db_session.commit()

    response = client.get(BASE_URL)

    assert response.status_code == 200
    assert response.json() == []


def test_admin_can_include_inactive_products(
    client,
    db_session,
):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    product = create_product(db_session)

    db_product = db_session.get(
        Product,
        uuid.UUID(product["id"]),
    )
    db_product.is_active = False
    db_session.commit()

    response = client.get(
        BASE_URL,
        params={"include_inactive": True},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_customer_cannot_include_inactive_products(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.get(
        BASE_URL,
        params={"include_inactive": True},
    )

    assert response.status_code == 403


# --------------------------------------------------
# Product retrieval
# --------------------------------------------------

def test_customer_can_get_product(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    product = create_product(db_session)

    response = client.get(
        f"{BASE_URL}/{product['id']}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == product["id"]


def test_nonexistent_product_returns_404(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.get(
        f"{BASE_URL}/{uuid.uuid4()}"
    )

    assert response.status_code == 404


def test_customer_cannot_get_inactive_product(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    product = create_product(db_session)

    db_product = db_session.get(
        Product,
        uuid.UUID(product["id"]),
    )
    db_product.is_active = False
    db_session.commit()

    response = client.get(
        f"{BASE_URL}/{product['id']}"
    )

    assert response.status_code == 404


# --------------------------------------------------
# Product updates
# --------------------------------------------------

def test_admin_can_update_product(client, db_session):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    product = create_product(db_session)

    response = client.put(
        f"{BASE_URL}/{product['id']}",
        json={
            "name": "Updated Headphones",
            "price": "1999.00",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Headphones"
    assert response.json()["price"] == "1999.00"


def test_customer_cannot_update_product(client, db_session):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    product = create_product(db_session)

    response = client.put(
        f"{BASE_URL}/{product['id']}",
        json={"name": "Unauthorized Update"},
    )

    assert response.status_code == 403


def test_duplicate_sku_update_returns_conflict(
    client,
    db_session,
):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    first = create_product(db_session)
    second = create_product(db_session)

    response = client.put(
        f"{BASE_URL}/{second['id']}",
        json={"sku": first["sku"]},
    )

    assert response.status_code == 409


def test_empty_product_update_returns_422(client, db_session):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    product = create_product(db_session)

    response = client.put(
        f"{BASE_URL}/{product['id']}",
        json={},
    )

    assert response.status_code == 422


# --------------------------------------------------
# Product deactivation
# --------------------------------------------------

def test_admin_can_deactivate_product(client, db_session):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    product = create_product(db_session)

    response = client.patch(
        f"{BASE_URL}/{product['id']}/deactivate"
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_customer_cannot_deactivate_product(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    product = create_product(db_session)

    response = client.patch(
        f"{BASE_URL}/{product['id']}/deactivate"
    )

    assert response.status_code == 403


def test_repeated_deactivation_returns_conflict(
    client,
    db_session,
):
    admin = create_test_user(db_session, "admin")
    authenticate(client, admin)

    product = create_product(db_session)

    first = client.patch(
        f"{BASE_URL}/{product['id']}/deactivate"
    )
    second = client.patch(
        f"{BASE_URL}/{product['id']}/deactivate"
    )

    assert first.status_code == 200
    assert second.status_code == 409
