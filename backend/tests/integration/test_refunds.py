
# import uuid

# from datetime import datetime, timedelta, timezone
# from decimal import Decimal

# import pytest

# from app.core.security import hash_password, create_access_token
# from app.models.user import User
# from app.models.order import Order
# from app.models.shipment import Shipment
# from app.models.refund import Refund


# # --------------------------------------------------
# # TEST HELPERS
# # --------------------------------------------------

# def create_test_user(db_session, role="customer"):
#     user = User(
#         email=f"{uuid.uuid4().hex}@example.com",
#         password_hash=hash_password("TestPassword123!"),
#         role=role,
#         is_active=True,
#         is_verified=True,
#     )

#     db_session.add(user)
#     db_session.commit()
#     db_session.refresh(user)

#     return user


# def authenticate(client, user):
#     token = create_access_token(
#         user_id=str(user.id),
#         role=user.role,
#     )
#     client.cookies.set("access_token", token)


# def create_test_order(
#     db_session,
#     customer,
#     payment_status="paid",
#     delivered=True,
#     delivered_at=None,
# ):
#     order = Order(
#         order_number=f"HELIX-ORD-{uuid.uuid4().hex[:12].upper()}",
#         user_id=customer.id,
#         status="delivered" if delivered else "processing",
#         payment_status=payment_status,
#         payment_method="Card",
#         subtotal=Decimal("1000.00"),
#         shipping_fee=Decimal("0.00"),
#         total_amount=Decimal("1000.00"),
#         shipping_address="Test Address",
#         shipping_city="Hyderabad",
#         shipping_state="Telangana",
#         shipping_postal_code="500001",
#         shipping_country="India",
#     )

#     db_session.add(order)
#     db_session.flush()

#     if delivered:
#         shipment = Shipment(
#             order_id=order.id,
#             tracking_number=f"TRK-{uuid.uuid4().hex[:12].upper()}",
#             carrier="Test Carrier",
#             status="delivered",
#             delivered_at=(
#                 delivered_at
#                 or datetime.now(timezone.utc) - timedelta(days=2)
#             ),
#         )

#         db_session.add(shipment)

#     db_session.commit()
#     db_session.refresh(order)

#     return order


# def submit_valid_refund(client, order):
#     return client.post(
#         "/api/v1/refunds",
#         json={
#             "order_number": order.order_number,
#             "reason": "The product arrived damaged and defective.",
#         },
#     )


# # --------------------------------------------------
# # REFUND CREATION
# # --------------------------------------------------

# def test_customer_can_create_refund_request(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")

#     order = create_test_order(db_session, customer)

#     authenticate(client, customer)

#     response = submit_valid_refund(client, order)

#     assert response.status_code == 201

#     data = response.json()

#     assert data["order_id"] == str(order.id)
#     assert Decimal(data["amount"]) == Decimal("1000.00")
#     assert data["status"] == "requested"
#     assert data["assigned_agent_id"] == str(agent.id)
#     assert data["reviewed_by"] is None
#     assert data["reviewed_at"] is None


# def test_refund_request_requires_authentication(client):
#     response = client.post(
#         "/api/v1/refunds",
#         json={
#             "order_number": "HELIX-ORD-UNKNOWN",
#             "reason": "The product arrived damaged.",
#         },
#     )

#     assert response.status_code == 401


# def test_support_agent_cannot_create_refund(
#     client,
#     db_session,
# ):
#     agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     authenticate(client, agent)

#     response = client.post(
#         "/api/v1/refunds",
#         json={
#             "order_number": "HELIX-ORD-UNKNOWN",
#             "reason": "The product arrived damaged.",
#         },
#     )

#     assert response.status_code == 403


# def test_customer_cannot_request_refund_for_another_customer(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     another_customer = create_test_user(db_session)

#     order = create_test_order(db_session, another_customer)

#     authenticate(client, customer)

#     response = submit_valid_refund(client, order)

#     assert response.status_code == 404


# # --------------------------------------------------
# # REFUND ELIGIBILITY VALIDATION
# # --------------------------------------------------

# def test_unpaid_order_cannot_be_refunded(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     order = create_test_order(
#         db_session,
#         customer,
#         payment_status="pending",
#     )

#     authenticate(client, customer)

#     response = submit_valid_refund(client, order)

#     assert response.status_code == 400
#     assert "paid orders" in response.json()["detail"]


# def test_order_without_delivery_verification_cannot_be_refunded(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     order = create_test_order(
#         db_session,
#         customer,
#         delivered=False,
#     )

#     authenticate(client, customer)

#     response = submit_valid_refund(client, order)

#     assert response.status_code == 400
#     assert "delivery information" in response.json()["detail"]


# def test_expired_refund_window_is_rejected(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     order = create_test_order(
#         db_session,
#         customer,
#         delivered_at=(
#             datetime.now(timezone.utc) - timedelta(days=9)
#         ),
#     )

#     authenticate(client, customer)

#     response = submit_valid_refund(client, order)

#     assert response.status_code == 400
#     assert "window has expired" in response.json()["detail"]


# def test_duplicate_pending_refund_is_rejected(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")

#     order = create_test_order(db_session, customer)

#     existing_refund = Refund(
#         order_id=order.id,
#         amount=Decimal("1000.00"),
#         reason="The product arrived damaged.",
#         status="requested",
#         assigned_agent_id=agent.id,
#     )

#     db_session.add(existing_refund)
#     db_session.commit()

#     authenticate(client, customer)

#     response = submit_valid_refund(client, order)

#     assert response.status_code == 400
#     assert "already awaiting review" in response.json()["detail"]




# # --------------------------------------------------
# # HUMAN-IN-THE-LOOP REVIEW
# # --------------------------------------------------

# def create_pending_refund(
#     db_session,
#     customer,
#     agent=None,
# ):
#     order = create_test_order(db_session, customer)

#     refund = Refund(
#         order_id=order.id,
#         amount=Decimal("1000.00"),
#         reason="The product arrived damaged.",
#         status="requested",
#         assigned_agent_id=agent.id if agent else None,
#     )

#     db_session.add(refund)
#     db_session.commit()
#     db_session.refresh(refund)

#     return refund


# def test_assigned_agent_can_approve_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         agent,
#     )

#     authenticate(client, agent)

#     response = client.patch(
#         f"/api/v1/refunds/{refund.id}/review",
#         json={
#             "status": "approved",
#             "decision_notes": "Evidence reviewed and refund approved.",
#         },
#     )

#     assert response.status_code == 200

#     data = response.json()

#     assert data["status"] == "approved"
#     assert data["reviewed_by"] == str(agent.id)
#     assert data["reviewed_at"] is not None
#     assert data["decision_notes"] == (
#         "Evidence reviewed and refund approved."
#     )


# def test_assigned_agent_can_reject_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         agent,
#     )

#     authenticate(client, agent)

#     response = client.patch(
#         f"/api/v1/refunds/{refund.id}/review",
#         json={
#             "status": "rejected",
#             "decision_notes": "Eligibility criteria were not met.",
#         },
#     )

#     assert response.status_code == 200
#     assert response.json()["status"] == "rejected"
#     assert response.json()["reviewed_by"] == str(agent.id)


# def test_unassigned_agent_cannot_review_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     assigned_agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )
#     another_agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         assigned_agent,
#     )

#     authenticate(client, another_agent)

#     response = client.patch(
#         f"/api/v1/refunds/{refund.id}/review",
#         json={
#             "status": "approved",
#             "decision_notes": "Attempted unauthorized approval.",
#         },
#     )

#     assert response.status_code == 403


# def test_admin_can_review_any_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")
#     admin = create_test_user(db_session, role="admin")

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         agent,
#     )

#     authenticate(client, admin)

#     response = client.patch(
#         f"/api/v1/refunds/{refund.id}/review",
#         json={
#             "status": "approved",
#             "decision_notes": "Admin reviewed and approved request.",
#         },
#     )

#     assert response.status_code == 200
#     assert response.json()["status"] == "approved"
#     assert response.json()["reviewed_by"] == str(admin.id)


# def test_customer_cannot_access_pending_refund_queue(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     authenticate(client, customer)

#     response = client.get("/api/v1/refunds/pending")

#     assert response.status_code == 403


# def test_refund_cannot_be_reviewed_twice(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         agent,
#     )

#     authenticate(client, agent)

#     first_response = client.patch(
#         f"/api/v1/refunds/{refund.id}/review",
#         json={
#             "status": "approved",
#             "decision_notes": "Approved after verification.",
#         },
#     )

#     assert first_response.status_code == 200

#     second_response = client.patch(
#         f"/api/v1/refunds/{refund.id}/review",
#         json={
#             "status": "rejected",
#             "decision_notes": "Trying to change the decision.",
#         },
#     )

#     assert second_response.status_code == 400
#     assert "already been reviewed" in second_response.json()["detail"]



# # --------------------------------------------------
# # REFUND ACCESS CONTROL AND LISTING
# # --------------------------------------------------

# def test_customer_can_list_only_own_refunds(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     another_customer = create_test_user(db_session)

#     own_refund = create_pending_refund(
#         db_session,
#         customer,
#     )

#     create_pending_refund(
#         db_session,
#         another_customer,
#     )

#     authenticate(client, customer)

#     response = client.get("/api/v1/refunds/my")

#     assert response.status_code == 200

#     data = response.json()

#     assert len(data) == 1
#     assert data[0]["id"] == str(own_refund.id)


# def test_customer_cannot_view_another_customers_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     another_customer = create_test_user(db_session)

#     refund = create_pending_refund(
#         db_session,
#         another_customer,
#     )

#     authenticate(client, customer)

#     response = client.get(
#         f"/api/v1/refunds/{refund.id}"
#     )

#     assert response.status_code == 403


# def test_assigned_agent_can_view_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)
#     agent = create_test_user(db_session, role="support_agent")

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         agent,
#     )

#     authenticate(client, agent)

#     response = client.get(
#         f"/api/v1/refunds/{refund.id}"
#     )

#     assert response.status_code == 200
#     assert response.json()["id"] == str(refund.id)


# def test_unassigned_agent_cannot_view_refund(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     assigned_agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     another_agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     refund = create_pending_refund(
#         db_session,
#         customer,
#         assigned_agent,
#     )

#     authenticate(client, another_agent)

#     response = client.get(
#         f"/api/v1/refunds/{refund.id}"
#     )

#     assert response.status_code == 403


# def test_agent_pending_queue_shows_only_assigned_refunds(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     another_agent = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     own_refund = create_pending_refund(
#         db_session,
#         customer,
#         agent,
#     )

#     create_pending_refund(
#         db_session,
#         customer,
#         another_agent,
#     )

#     authenticate(client, agent)

#     response = client.get("/api/v1/refunds/pending")

#     assert response.status_code == 200

#     data = response.json()

#     assert len(data) == 1
#     assert data[0]["id"] == str(own_refund.id)


# def test_admin_pending_queue_shows_all_refunds(
#     client,
#     db_session,
# ):
#     customer = create_test_user(db_session)

#     agent_one = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     agent_two = create_test_user(
#         db_session,
#         role="support_agent",
#     )

#     admin = create_test_user(db_session, role="admin")

#     refund_one = create_pending_refund(
#         db_session,
#         customer,
#         agent_one,
#     )

#     refund_two = create_pending_refund(
#         db_session,
#         customer,
#         agent_two,
#     )

#     authenticate(client, admin)

#     response = client.get("/api/v1/refunds/pending")

#     assert response.status_code == 200

#     returned_ids = {
#         item["id"] for item in response.json()
#     }

#     assert returned_ids == {
#         str(refund_one.id),
#         str(refund_two.id),
#     }


# def test_customer_refund_list_requires_authentication(client):
#     response = client.get("/api/v1/refunds/my")

#     assert response.status_code == 401


























import uuid

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.shipment import Shipment
from app.models.refund import Refund


# --------------------------------------------------
# TEST HELPERS
# --------------------------------------------------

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


def create_test_order(
    db_session,
    customer,
    payment_status="paid",
    delivered=True,
    delivered_at=None,
):
    product = Product(
        sku=f"TEST-{uuid.uuid4().hex[:12].upper()}",
        name="Test Refund Product",
        price=Decimal("500.00"),
        stock_quantity=10,
        is_active=True,
    )

    db_session.add(product)
    db_session.flush()

    order = Order(
        order_number=f"HELIX-ORD-{uuid.uuid4().hex[:12].upper()}",
        user_id=customer.id,
        status="delivered" if delivered else "processing",
        payment_status=payment_status,
        payment_method="Card",
        subtotal=Decimal("1000.00"),
        shipping_fee=Decimal("0.00"),
        total_amount=Decimal("1000.00"),
        shipping_address="Test Address",
        shipping_city="Hyderabad",
        shipping_state="Telangana",
        shipping_postal_code="500001",
        shipping_country="India",
    )

    db_session.add(order)
    db_session.flush()

    order_item = OrderItem(
        order_id=order.id,
        product_id=product.id,
        quantity=2,
        unit_price=Decimal("500.00"),
        subtotal=Decimal("1000.00"),
    )

    db_session.add(order_item)

    if delivered:
        shipment = Shipment(
            order_id=order.id,
            tracking_number=f"TRK-{uuid.uuid4().hex[:12].upper()}",
            carrier="Test Carrier",
            status="delivered",
            delivered_at=(
                delivered_at
                or datetime.now(timezone.utc) - timedelta(days=2)
            ),
        )

        db_session.add(shipment)

    db_session.commit()
    db_session.refresh(order)
    db_session.refresh(order_item)

    # Temporary test-only reference to the purchased item.
    order.test_item_id = order_item.id

    return order


def submit_valid_refund(client, order, quantity=2):
    return client.post(
        "/api/v1/refunds",
        json={
            "order_number": order.order_number,
            "order_item_id": str(order.test_item_id),
            "quantity": quantity,
            "reason": "The product arrived damaged and defective.",
        },
    )


def create_pending_refund(
    db_session,
    customer,
    agent=None,
):
    order = create_test_order(db_session, customer)

    refund = Refund(
        order_id=order.id,
        order_item_id=order.test_item_id,
        quantity=2,
        amount=Decimal("1000.00"),
        reason="The product arrived damaged.",
        status="requested",
        assigned_agent_id=agent.id if agent else None,
    )

    db_session.add(refund)
    db_session.commit()
    db_session.refresh(refund)

    return refund


# --------------------------------------------------
# REFUND CREATION
# --------------------------------------------------

def test_customer_can_create_refund_request(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)

    authenticate(client, customer)

    response = submit_valid_refund(client, order)

    assert response.status_code == 201

    data = response.json()

    assert data["order_id"] == str(order.id)
    assert data["order_item_id"] == str(order.test_item_id)
    assert data["quantity"] == 2
    assert Decimal(data["amount"]) == Decimal("1000.00")
    assert data["status"] == "requested"
    assert data["assigned_agent_id"] == str(agent.id)
    assert data["reviewed_by"] is None
    assert data["reviewed_at"] is None


def test_refund_request_requires_authentication(client):
    response = client.post(
        "/api/v1/refunds",
        json={
            "order_number": "HELIX-ORD-UNKNOWN",
            "order_item_id": str(uuid.uuid4()),
            "quantity": 1,
            "reason": "The product arrived damaged.",
        },
    )

    assert response.status_code == 401


def test_support_agent_cannot_create_refund(
    client,
    db_session,
):
    agent = create_test_user(
        db_session,
        role="support_agent",
    )

    authenticate(client, agent)

    response = client.post(
        "/api/v1/refunds",
        json={
            "order_number": "HELIX-ORD-UNKNOWN",
            "order_item_id": str(uuid.uuid4()),
            "quantity": 1,
            "reason": "The product arrived damaged.",
        },
    )

    assert response.status_code == 403


def test_customer_cannot_request_refund_for_another_customer(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    order = create_test_order(db_session, another_customer)

    authenticate(client, customer)

    response = submit_valid_refund(client, order)

    assert response.status_code == 404


# --------------------------------------------------
# REFUND ELIGIBILITY VALIDATION
# --------------------------------------------------

def test_unpaid_order_cannot_be_refunded(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    order = create_test_order(
        db_session,
        customer,
        payment_status="pending",
    )

    authenticate(client, customer)

    response = submit_valid_refund(client, order)

    assert response.status_code == 400
    assert "paid orders" in response.json()["detail"]


def test_order_without_delivery_verification_cannot_be_refunded(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    order = create_test_order(
        db_session,
        customer,
        delivered=False,
    )

    authenticate(client, customer)

    response = submit_valid_refund(client, order)

    assert response.status_code == 400
    assert "delivery information" in response.json()["detail"]


def test_expired_refund_window_is_rejected(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    order = create_test_order(
        db_session,
        customer,
        delivered_at=(
            datetime.now(timezone.utc) - timedelta(days=9)
        ),
    )

    authenticate(client, customer)

    response = submit_valid_refund(client, order)

    assert response.status_code == 400
    assert "window has expired" in response.json()["detail"]


def test_duplicate_pending_refund_is_rejected(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)

    existing_refund = Refund(
        order_id=order.id,
        order_item_id=order.test_item_id,
        quantity=2,
        amount=Decimal("1000.00"),
        reason="The product arrived damaged.",
        status="requested",
        assigned_agent_id=agent.id,
    )

    db_session.add(existing_refund)
    db_session.commit()

    authenticate(client, customer)

    response = submit_valid_refund(client, order)

    assert response.status_code == 400
    assert "already awaiting review" in response.json()["detail"]


# --------------------------------------------------
# HUMAN-IN-THE-LOOP REVIEW
# --------------------------------------------------

def test_assigned_agent_can_approve_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    refund = create_pending_refund(
        db_session,
        customer,
        agent,
    )

    authenticate(client, agent)

    response = client.patch(
        f"/api/v1/refunds/{refund.id}/review",
        json={
            "status": "approved",
            "decision_notes": "Evidence reviewed and refund approved.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "approved"
    assert data["reviewed_by"] == str(agent.id)
    assert data["reviewed_at"] is not None
    assert data["decision_notes"] == (
        "Evidence reviewed and refund approved."
    )


def test_assigned_agent_can_reject_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    refund = create_pending_refund(
        db_session,
        customer,
        agent,
    )

    authenticate(client, agent)

    response = client.patch(
        f"/api/v1/refunds/{refund.id}/review",
        json={
            "status": "rejected",
            "decision_notes": "Eligibility criteria were not met.",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
    assert response.json()["reviewed_by"] == str(agent.id)


def test_unassigned_agent_cannot_review_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    assigned_agent = create_test_user(
        db_session,
        role="support_agent",
    )

    another_agent = create_test_user(
        db_session,
        role="support_agent",
    )

    refund = create_pending_refund(
        db_session,
        customer,
        assigned_agent,
    )

    authenticate(client, another_agent)

    response = client.patch(
        f"/api/v1/refunds/{refund.id}/review",
        json={
            "status": "approved",
            "decision_notes": "Attempted unauthorized approval.",
        },
    )

    assert response.status_code == 403


def test_admin_can_review_any_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")
    admin = create_test_user(db_session, role="admin")

    refund = create_pending_refund(
        db_session,
        customer,
        agent,
    )

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/refunds/{refund.id}/review",
        json={
            "status": "approved",
            "decision_notes": "Admin reviewed and approved request.",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approved"
    assert response.json()["reviewed_by"] == str(admin.id)


def test_customer_cannot_access_pending_refund_queue(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    authenticate(client, customer)

    response = client.get("/api/v1/refunds/pending")

    assert response.status_code == 403


def test_refund_cannot_be_reviewed_twice(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    refund = create_pending_refund(
        db_session,
        customer,
        agent,
    )

    authenticate(client, agent)

    first_response = client.patch(
        f"/api/v1/refunds/{refund.id}/review",
        json={
            "status": "approved",
            "decision_notes": "Approved after verification.",
        },
    )

    assert first_response.status_code == 200

    second_response = client.patch(
        f"/api/v1/refunds/{refund.id}/review",
        json={
            "status": "rejected",
            "decision_notes": "Trying to change the decision.",
        },
    )

    assert second_response.status_code == 400
    assert "already been reviewed" in second_response.json()["detail"]


# --------------------------------------------------
# REFUND ACCESS CONTROL AND LISTING
# --------------------------------------------------

def test_customer_can_list_only_own_refunds(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    own_refund = create_pending_refund(
        db_session,
        customer,
    )

    create_pending_refund(
        db_session,
        another_customer,
    )

    authenticate(client, customer)

    response = client.get("/api/v1/refunds/my")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(own_refund.id)


def test_customer_cannot_view_another_customers_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    refund = create_pending_refund(
        db_session,
        another_customer,
    )

    authenticate(client, customer)

    response = client.get(
        f"/api/v1/refunds/{refund.id}"
    )

    assert response.status_code == 403


def test_assigned_agent_can_view_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    refund = create_pending_refund(
        db_session,
        customer,
        agent,
    )

    authenticate(client, agent)

    response = client.get(
        f"/api/v1/refunds/{refund.id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(refund.id)


def test_unassigned_agent_cannot_view_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    assigned_agent = create_test_user(
        db_session,
        role="support_agent",
    )

    another_agent = create_test_user(
        db_session,
        role="support_agent",
    )

    refund = create_pending_refund(
        db_session,
        customer,
        assigned_agent,
    )

    authenticate(client, another_agent)

    response = client.get(
        f"/api/v1/refunds/{refund.id}"
    )

    assert response.status_code == 403


def test_agent_pending_queue_shows_only_assigned_refunds(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    agent = create_test_user(
        db_session,
        role="support_agent",
    )

    another_agent = create_test_user(
        db_session,
        role="support_agent",
    )

    own_refund = create_pending_refund(
        db_session,
        customer,
        agent,
    )

    create_pending_refund(
        db_session,
        customer,
        another_agent,
    )

    authenticate(client, agent)

    response = client.get("/api/v1/refunds/pending")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(own_refund.id)


def test_admin_pending_queue_shows_all_refunds(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    agent_one = create_test_user(
        db_session,
        role="support_agent",
    )

    agent_two = create_test_user(
        db_session,
        role="support_agent",
    )

    admin = create_test_user(db_session, role="admin")

    refund_one = create_pending_refund(
        db_session,
        customer,
        agent_one,
    )

    refund_two = create_pending_refund(
        db_session,
        customer,
        agent_two,
    )

    authenticate(client, admin)

    response = client.get("/api/v1/refunds/pending")

    assert response.status_code == 200

    returned_ids = {
        item["id"] for item in response.json()
    }

    assert returned_ids == {
        str(refund_one.id),
        str(refund_two.id),
    }


def test_customer_refund_list_requires_authentication(client):
    response = client.get("/api/v1/refunds/my")

    assert response.status_code == 401





def test_customer_can_request_partial_quantity_refund(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)

    authenticate(client, customer)

    response = submit_valid_refund(
        client,
        order,
        quantity=1,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["order_item_id"] == str(order.test_item_id)
    assert data["quantity"] == 1
    assert Decimal(data["amount"]) == Decimal("500.00")
    assert data["status"] == "requested"
    
def test_customer_cannot_refund_more_than_purchased_quantity(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)

    authenticate(client, customer)

    response = submit_valid_refund(
        client,
        order,
        quantity=3,
    )

    assert response.status_code == 400
    assert "Only 2 unit(s) remain eligible" in response.json()["detail"]
    


def test_customer_cannot_refund_item_from_another_order(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)
    another_order = create_test_order(db_session, customer)

    authenticate(client, customer)

    response = client.post(
        "/api/v1/refunds",
        json={
            "order_number": order.order_number,
            "order_item_id": str(another_order.test_item_id),
            "quantity": 1,
            "reason": "The product arrived damaged and defective.",
        },
    )

    assert response.status_code == 404
    assert "selected item was not found" in response.json()["detail"]
    
    

def test_customer_cannot_exceed_remaining_quantity_after_approval(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)

    authenticate(client, customer)

    first_response = submit_valid_refund(
        client,
        order,
        quantity=1,
    )

    assert first_response.status_code == 201

    refund_id = first_response.json()["id"]

    authenticate(client, agent)

    review_response = client.patch(
        f"/api/v1/refunds/{refund_id}/review",
        json={
            "status": "approved",
            "decision_notes": "Verified damaged product.",
        },
    )

    assert review_response.status_code == 200

    authenticate(client, customer)

    second_response = submit_valid_refund(
        client,
        order,
        quantity=2,
    )

    assert second_response.status_code == 400
    assert "Only 1 unit(s) remain eligible" in second_response.json()["detail"]
    
    

def test_customer_can_request_refund_again_after_rejection(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    order = create_test_order(db_session, customer)

    authenticate(client, customer)

    first_response = submit_valid_refund(
        client,
        order,
        quantity=1,
    )

    assert first_response.status_code == 201

    refund_id = first_response.json()["id"]

    authenticate(client, agent)

    review_response = client.patch(
        f"/api/v1/refunds/{refund_id}/review",
        json={
            "status": "rejected",
            "decision_notes": "Insufficient evidence provided.",
        },
    )

    assert review_response.status_code == 200

    authenticate(client, customer)

    second_response = submit_valid_refund(
        client,
        order,
        quantity=1,
    )

    assert second_response.status_code == 201
    assert second_response.json()["quantity"] == 1
    assert second_response.json()["amount"] == "500.00"
    assert second_response.json()["status"] == "requested"