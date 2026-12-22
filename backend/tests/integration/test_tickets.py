
import uuid

from unittest.mock import Mock

import pytest

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.ticket import Ticket
from app.models.ticket_message import TicketMessage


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


def create_test_ticket(
    db_session,
    customer,
    assigned_agent=None,
    **overrides,
):
    payload = {
        "ticket_number": f"HELIX-TKT-{uuid.uuid4().hex[:12].upper()}",
        "customer_id": customer.id,
        "assigned_agent_id": (
            assigned_agent.id if assigned_agent else None
        ),
        "subject": "Delayed order",
        "description": "My order has not arrived yet.",
        "category": "delivery",
        "priority": "normal",
        "status": "open",
        "source": "manual",
    }

    payload.update(overrides)

    ticket = Ticket(**payload)

    db_session.add(ticket)
    db_session.commit()
    db_session.refresh(ticket)

    return ticket


# --------------------------------------------------
# CREATE TICKETS
# --------------------------------------------------

def test_create_ticket_success(client, db_session):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    authenticate(client, customer)

    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Delayed delivery",
            "description": "My order has not arrived after the expected date.",
            "category": "delivery",
            "priority": "high",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["customer_id"] == str(customer.id)
    assert data["assigned_agent_id"] == str(agent.id)
    assert data["subject"] == "Delayed delivery"
    assert data["category"] == "delivery"
    assert data["priority"] == "high"
    assert data["status"] == "open"
    assert data["source"] == "manual"
    assert data["ticket_number"].startswith("HELIX-TKT-")


def test_create_ticket_without_available_agent(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    authenticate(client, customer)

    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Payment issue",
            "description": "I was charged twice for the same order.",
            "category": "payment",
            "priority": "normal",
        },
    )

    assert response.status_code == 201
    assert response.json()["assigned_agent_id"] is None


def test_create_ticket_unauthenticated(client):
    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Delivery issue",
            "description": "My order has not arrived.",
        },
    )

    assert response.status_code == 401


def test_support_agent_cannot_create_ticket(
    client,
    db_session,
):
    agent = create_test_user(db_session, role="support_agent")

    authenticate(client, agent)

    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Delivery issue",
            "description": "My order has not arrived.",
        },
    )

    assert response.status_code == 403


def test_create_ticket_rejects_invalid_subject(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "AB",
            "description": "My order has not arrived.",
        },
    )

    assert response.status_code == 422


def test_create_ticket_rejects_invalid_description(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.post(
        "/api/v1/tickets",
        json={
            "subject": "Delivery issue",
            "description": "Short",
        },
    )

    assert response.status_code == 422


# --------------------------------------------------
# CUSTOMER TICKET LIST
# --------------------------------------------------

def test_customer_can_list_own_tickets(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    own_ticket = create_test_ticket(db_session, customer)

    create_test_ticket(db_session, another_customer)

    authenticate(client, customer)

    response = client.get("/api/v1/tickets/my")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(own_ticket.id)


def test_customer_ticket_list_unauthenticated(client):
    response = client.get("/api/v1/tickets/my")

    assert response.status_code == 401


def test_support_agent_cannot_access_customer_ticket_list(
    client,
    db_session,
):
    agent = create_test_user(db_session, role="support_agent")

    authenticate(client, agent)

    response = client.get("/api/v1/tickets/my")

    assert response.status_code == 403


# --------------------------------------------------
# ASSIGNED TICKET LIST
# --------------------------------------------------

def test_agent_can_list_only_assigned_tickets(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")
    another_agent = create_test_user(db_session, role="support_agent")

    assigned_ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    create_test_ticket(
        db_session,
        customer,
        assigned_agent=another_agent,
    )

    authenticate(client, agent)

    response = client.get("/api/v1/tickets/assigned")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == str(assigned_ticket.id)


def test_admin_can_list_all_tickets(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")
    another_agent = create_test_user(db_session, role="support_agent")
    admin = create_test_user(db_session, role="admin")

    create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    create_test_ticket(
        db_session,
        customer,
        assigned_agent=another_agent,
    )

    create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.get("/api/v1/tickets/assigned")

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_customer_cannot_access_assigned_ticket_list(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.get("/api/v1/tickets/assigned")

    assert response.status_code == 403


# --------------------------------------------------
# GET SINGLE TICKET
# --------------------------------------------------

def test_customer_can_get_own_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    ticket = create_test_ticket(db_session, customer)

    authenticate(client, customer)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(ticket.id)


def test_customer_cannot_get_another_customers_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    ticket = create_test_ticket(db_session, another_customer)

    authenticate(client, customer)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}"
    )

    assert response.status_code == 403


def test_agent_can_get_assigned_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    authenticate(client, agent)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}"
    )

    assert response.status_code == 200


def test_agent_cannot_get_unassigned_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, agent)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}"
    )

    assert response.status_code == 403


def test_admin_can_get_any_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}"
    )

    assert response.status_code == 200


def test_get_nonexistent_ticket_returns_404(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.get(
        f"/api/v1/tickets/{uuid.uuid4()}"
    )

    assert response.status_code == 404


# --------------------------------------------------
# UPDATE TICKETS
# --------------------------------------------------

def test_assigned_agent_can_update_ticket_status(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    authenticate(client, agent)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_agent_cannot_update_another_agents_ticket(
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

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=assigned_agent,
    )

    authenticate(client, another_agent)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"status": "in_progress"},
    )

    assert response.status_code == 403


def test_admin_can_update_ticket_priority(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"priority": "urgent"},
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "urgent"


def test_admin_can_reassign_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    first_agent = create_test_user(
        db_session,
        role="support_agent",
    )
    second_agent = create_test_user(
        db_session,
        role="support_agent",
    )
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=first_agent,
    )

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"assigned_agent_id": str(second_agent.id)},
    )

    assert response.status_code == 200
    assert response.json()["assigned_agent_id"] == str(second_agent.id)


def test_agent_cannot_reassign_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")
    another_agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    authenticate(client, agent)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"assigned_agent_id": str(another_agent.id)},
    )

    assert response.status_code == 403


def test_admin_cannot_assign_inactive_or_invalid_agent(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"assigned_agent_id": str(uuid.uuid4())},
    )

    assert response.status_code == 400


def test_admin_can_resolve_ticket_and_set_closed_at(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={
            "status": "resolved",
            "resolution": "Refund processed successfully.",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"
    assert response.json()["resolution"] == "Refund processed successfully."
    assert response.json()["closed_at"] is not None


def test_reopening_ticket_clears_closed_at(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(
        db_session,
        customer,
        status="closed",
    )

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"status": "open"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "open"
    assert response.json()["closed_at"] is None


def test_update_ticket_without_fields_returns_400(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={},
    )

    assert response.status_code == 400


def test_customer_cannot_update_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    ticket = create_test_ticket(db_session, customer)

    authenticate(client, customer)

    response = client.patch(
        f"/api/v1/tickets/{ticket.id}",
        json={"status": "resolved"},
    )

    assert response.status_code == 403


def test_update_nonexistent_ticket_returns_404(
    client,
    db_session,
):
    admin = create_test_user(db_session, role="admin")
    authenticate(client, admin)

    response = client.patch(
        f"/api/v1/tickets/{uuid.uuid4()}",
        json={"status": "resolved"},
    )

    assert response.status_code == 404


# --------------------------------------------------
# TICKET MESSAGES
# --------------------------------------------------

def test_customer_can_send_ticket_message(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    ticket = create_test_ticket(db_session, customer)

    authenticate(client, customer)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "Can you provide an update?"},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["ticket_id"] == str(ticket.id)
    assert data["sender_id"] == str(customer.id)
    assert data["message"] == "Can you provide an update?"

    saved_message = db_session.query(TicketMessage).filter_by(
        ticket_id=ticket.id
    ).first()

    assert saved_message is not None


def test_assigned_agent_can_send_ticket_message(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    authenticate(client, agent)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "I am checking your order."},
    )

    assert response.status_code == 201
    assert response.json()["sender_id"] == str(agent.id)


def test_admin_can_send_ticket_message(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "I am reviewing this issue."},
    )

    assert response.status_code == 201


def test_other_customer_cannot_send_ticket_message(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, another_customer)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "Unauthorized message"},
    )

    assert response.status_code == 403


def test_unassigned_agent_cannot_send_ticket_message(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, agent)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "Unauthorized agent message"},
    )

    assert response.status_code == 403


def test_cannot_send_message_to_resolved_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    ticket = create_test_ticket(
        db_session,
        customer,
        status="resolved",
    )

    authenticate(client, customer)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "I have another question."},
    )

    assert response.status_code == 400


def test_cannot_send_message_to_closed_ticket(
    client,
    db_session,
):
    customer = create_test_user(db_session)

    ticket = create_test_ticket(
        db_session,
        customer,
        status="closed",
    )

    authenticate(client, customer)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "I have another question."},
    )

    assert response.status_code == 400


def test_whitespace_ticket_message_returns_400(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    ticket = create_test_ticket(db_session, customer)

    authenticate(client, customer)

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "   "},
    )

    assert response.status_code == 400



def test_other_customer_cannot_get_ticket_messages(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    another_customer = create_test_user(db_session)

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, another_customer)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}/messages"
    )

    assert response.status_code == 403


def test_agent_can_get_assigned_ticket_messages(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    agent = create_test_user(db_session, role="support_agent")

    ticket = create_test_ticket(
        db_session,
        customer,
        assigned_agent=agent,
    )

    authenticate(client, agent)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}/messages"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_admin_can_get_ticket_messages(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    admin = create_test_user(db_session, role="admin")

    ticket = create_test_ticket(db_session, customer)

    authenticate(client, admin)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}/messages"
    )

    assert response.status_code == 200


def test_get_messages_for_nonexistent_ticket_returns_404(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.get(
        f"/api/v1/tickets/{uuid.uuid4()}/messages"
    )

    assert response.status_code == 404


def test_send_message_to_nonexistent_ticket_returns_404(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    authenticate(client, customer)

    response = client.post(
        f"/api/v1/tickets/{uuid.uuid4()}/messages",
        json={"message": "Please check my issue."},
    )

    assert response.status_code == 404


def test_ticket_message_endpoint_requires_authentication(
    client,
    db_session,
):
    customer = create_test_user(db_session)
    ticket = create_test_ticket(db_session, customer)

    response = client.get(
        f"/api/v1/tickets/{ticket.id}/messages"
    )

    assert response.status_code == 401

    response = client.post(
        f"/api/v1/tickets/{ticket.id}/messages",
        json={"message": "Hello"},
    )

    assert response.status_code == 401
