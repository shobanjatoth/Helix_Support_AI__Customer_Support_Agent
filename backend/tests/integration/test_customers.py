from app.models.customer_profile import CustomerProfile
from app.models.user import User


CUSTOMER_DATA = {
    "email": "customer_test@example.com",
    "password": "TestPassword@123",
    "full_name": "Original Customer",
    "phone": "9876543210",
}


def register_and_login(client, email, full_name):
    data = {
        **CUSTOMER_DATA,
        "email": email,
        "full_name": full_name,
    }

    response = client.post("/api/v1/auth/signup", json=data)
    assert response.status_code == 201


def test_get_customer_profile(client):
    register_and_login(
        client,
        "profile@example.com",
        "Profile Customer",
    )

    response = client.get("/api/v1/customers/profile")

    assert response.status_code == 200
    assert response.json()["full_name"] == "Profile Customer"
    assert response.json()["phone"] == CUSTOMER_DATA["phone"]


def test_update_customer_profile(client):
    register_and_login(
        client,
        "update@example.com",
        "Original Customer",
    )

    response = client.put(
        "/api/v1/customers/profile",
        json={
            "full_name": "Updated Customer",
            "city": "Hyderabad",
            "country": "India",
        },
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Customer"
    assert response.json()["city"] == "Hyderabad"
    assert response.json()["country"] == "India"


def test_partial_profile_update_preserves_other_fields(client):
    register_and_login(
        client,
        "partial@example.com",
        "Partial Customer",
    )

    response = client.put(
        "/api/v1/customers/profile",
        json={"city": "Hyderabad"},
    )

    assert response.status_code == 200
    assert response.json()["city"] == "Hyderabad"
    assert response.json()["full_name"] == "Partial Customer"
    assert response.json()["phone"] == CUSTOMER_DATA["phone"]


def test_profile_update_persists_in_database(client, db_session):
    register_and_login(
        client,
        "persist@example.com",
        "Persistence Customer",
    )

    client.put(
        "/api/v1/customers/profile",
        json={"city": "Hyderabad"},
    )

    user = db_session.query(User).filter_by(
        email="persist@example.com"
    ).first()

    profile = db_session.query(CustomerProfile).filter_by(
        user_id=user.id
    ).first()

    assert profile.city == "Hyderabad"


def test_get_profile_without_authentication(client):
    response = client.get("/api/v1/customers/profile")

    assert response.status_code == 401


def test_update_profile_without_authentication(client):
    response = client.put(
        "/api/v1/customers/profile",
        json={"city": "Hyderabad"},
    )

    assert response.status_code == 401


def test_invalid_full_name_rejected(client):
    register_and_login(
        client,
        "invalidname@example.com",
        "Valid Customer",
    )

    response = client.put(
        "/api/v1/customers/profile",
        json={"full_name": "A"},
    )

    assert response.status_code == 422


def test_customer_cannot_update_another_customer_profile(
    client,
    db_session,
):
    register_and_login(
        client,
        "first@example.com",
        "First Customer",
    )

    first_user = db_session.query(User).filter_by(
        email="first@example.com"
    ).first()

    first_profile = db_session.query(CustomerProfile).filter_by(
        user_id=first_user.id
    ).first()

    client.post(
        "/api/v1/auth/logout"
    )

    register_and_login(
        client,
        "second@example.com",
        "Second Customer",
    )

    response = client.put(
        "/api/v1/customers/profile",
        json={"full_name": "Hacked Customer"},
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Hacked Customer"

    db_session.refresh(first_profile)
    assert first_profile.full_name == "First Customer"
