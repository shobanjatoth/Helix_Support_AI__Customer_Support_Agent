import uuid

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.customer_profile import CustomerProfile


def create_test_user(db_session):
    user = User(
        email=f"{uuid.uuid4().hex}@example.com",
        password_hash=hash_password("TestPassword123!"),
        role="customer",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def create_test_profile(db_session, user, full_name):
    profile = CustomerProfile(
        user_id=user.id,
        full_name=full_name,
        city="Hyderabad",
        country="India",
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)
    return profile


def authenticate(client, user):
    token = create_access_token(
        user_id=str(user.id),
        role=user.role,
    )
    client.cookies.set("access_token", token)


def test_customer_can_only_view_own_profile(client, db_session):
    customer_a = create_test_user(db_session)
    customer_b = create_test_user(db_session)

    create_test_profile(db_session, customer_a, "Customer A")
    create_test_profile(db_session, customer_b, "Customer B")

    authenticate(client, customer_a)

    response = client.get("/api/v1/customers/profile")

    assert response.status_code == 200
    assert response.json()["user_id"] == str(customer_a.id)
    assert response.json()["full_name"] == "Customer A"


def test_customer_cannot_update_another_customers_profile(
    client,
    db_session,
):
    customer_a = create_test_user(db_session)
    customer_b = create_test_user(db_session)

    create_test_profile(db_session, customer_a, "Customer A")
    create_test_profile(db_session, customer_b, "Customer B")

    authenticate(client, customer_a)

    response = client.put(
        "/api/v1/customers/profile",
        json={
            "full_name": "Changed Customer",
            "user_id": str(customer_b.id),
        },
    )

    assert response.status_code == 200

    db_session.expire_all()

    other_profile = (
        db_session.query(CustomerProfile)
        .filter(CustomerProfile.user_id == customer_b.id)
        .first()
    )

    assert other_profile.full_name == "Customer B"