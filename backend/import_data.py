
import csv
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password

from app.models.user import User
from app.models.customer_profile import CustomerProfile
from app.models.product import Product
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.shipment import Shipment
from app.models.shipment_event import ShipmentEvent
from app.models.refund import Refund


DATA_DIR = Path(__file__).resolve().parent / "data"


REQUIRED_COLUMNS = {
    "users.csv": {
        "email", "password", "role", "is_active", "is_verified",
    },
    "customers.csv": {
        "customer_ref", "email", "full_name", "phone",
        "address", "city", "state", "postal_code", "country",
    },
    "products.csv": {
        "sku", "name", "description", "category", "brand",
        "price", "stock_quantity", "is_active",
    },
    "orders.csv": {
        "order_number", "customer_email", "status",
        "payment_status", "payment_method", "subtotal",
        "shipping_fee", "total_amount", "shipping_address",
        "shipping_city", "shipping_state",
        "shipping_postal_code", "shipping_country",
        "notes", "created_at",
    },
    "order_items.csv": {
        "order_number", "product_sku", "product_name",
        "quantity", "unit_price", "subtotal",
    },
    "shipments.csv": {
        "order_number", "tracking_number", "carrier", "status",
        "shipped_at", "estimated_delivery_at", "delivered_at",
    },
    "shipment_events.csv": {
        "tracking_number", "status", "location",
        "description", "event_time",
    },
    "refunds.csv": {
        "order_number", "amount", "reason", "status",
        "transaction_reference", "created_at",
    },
}


COUNTS = {}


def count(table, result):
    COUNTS.setdefault(
        table,
        {"inserted": 0, "skipped": 0},
    )
    COUNTS[table][result] += 1


def read_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(
                f"{filename} is empty or has no header."
            )

        actual_columns = {
            column.strip()
            for column in reader.fieldnames
            if column
        }

        required = REQUIRED_COLUMNS[filename]
        missing = required - actual_columns

        if missing:
            raise ValueError(
                f"{filename} is missing columns: "
                f"{sorted(missing)}"
            )

        return [
            {
                (key or "").strip(): (
                    value or ""
                ).strip()
                for key, value in row.items()
            }
            for row in reader
        ]


def required_value(row, field, filename):
    value = row.get(field, "").strip()

    if not value:
        raise ValueError(
            f"{filename}: '{field}' cannot be empty."
        )

    return value


def to_decimal(value, field):
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(
            f"Invalid decimal for {field}: {value!r}"
        )

def to_int(value, field):
    try:
        number = Decimal(str(value).strip())

        if not number.is_finite():
            raise ValueError

        if number != number.to_integral_value():
            raise ValueError

        return int(number)

    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(
            f"Invalid integer for {field}: {value!r}"
        )


def to_bool(value, field):
    value = str(value).strip().lower()

    if value in {"true", "1", "yes"}:
        return True

    if value in {"false", "0", "no"}:
        return False

    raise ValueError(
        f"Invalid boolean for {field}: {value!r}"
    )


def to_datetime(value, field):
    value = str(value or "").strip()

    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed

    except ValueError:
        raise ValueError(
            f"Invalid datetime for {field}: {value!r}"
        )


def validate_all_csv_files():
    print("\nValidating CSV files...")

    data = {}

    for filename in REQUIRED_COLUMNS:
        rows = read_csv(filename)
        data[filename] = rows

        print(
            f"[OK] {filename}: {len(rows)} records"
        )

    return data


def import_users(db, data):
    users_by_email = {}

    for row in data["users.csv"]:
        email = required_value(
            row, "email", "users.csv"
        ).lower()

        user = db.scalar(
            select(User).where(
                User.email == email
            )
        )

        if user:
            users_by_email[email] = user
            count("users", "skipped")
            continue

        password = required_value(
            row, "password", "users.csv"
        )

        role = required_value(
            row, "role", "users.csv"
        )

        if role not in {
            "customer",
            "support_agent",
            "admin",
        }:
            raise ValueError(
                f"Invalid role for {email}: {role}"
            )

        user = User(
            email=email,
            password_hash=hash_password(password),
            role=role,
            is_active=to_bool(
                row["is_active"], "is_active"
            ),
            is_verified=to_bool(
                row["is_verified"], "is_verified"
            ),
        )

        db.add(user)
        db.flush()

        users_by_email[email] = user
        count("users", "inserted")

    # Include existing users referenced by customers.csv
    for row in data["customers.csv"]:
        email = required_value(
            row, "email", "customers.csv"
        ).lower()

        if email not in users_by_email:
            user = db.scalar(
                select(User).where(
                    User.email == email
                )
            )

            if user:
                users_by_email[email] = user

    return users_by_email


def import_customers(db, data, users_by_email):
    for row in data["customers.csv"]:
        email = required_value(
            row, "email", "customers.csv"
        ).lower()

        user = users_by_email.get(email)

        if not user:
            raise ValueError(
                f"No user found for customer: {email}"
            )

        existing = db.scalar(
            select(CustomerProfile).where(
                CustomerProfile.user_id == user.id
            )
        )

        if existing:
            count("customers", "skipped")
            continue

        phone = (
            row.get("phone") or ""
        ).strip().lstrip("-")

        profile = CustomerProfile(
            user_id=user.id,
            full_name=required_value(
                row, "full_name", "customers.csv"
            ),
            phone=phone or None,
            address=row.get("address") or None,
            city=row.get("city") or None,
            state=row.get("state") or None,
            postal_code=row.get("postal_code") or None,
            country=row.get("country") or None,
        )

        db.add(profile)
        db.flush()

        count("customers", "inserted")


def import_products(db, data):
    products_by_sku = {}

    for row in data["products.csv"]:
        sku = required_value(
            row, "sku", "products.csv"
        )

        product = db.scalar(
            select(Product).where(
                Product.sku == sku
            )
        )

        if product:
            products_by_sku[sku] = product
            count("products", "skipped")
            continue

        product = Product(
            sku=sku,
            name=required_value(
                row, "name", "products.csv"
            ),
            description=row.get("description") or None,
            category=row.get("category") or None,
            brand=row.get("brand") or None,
            price=to_decimal(
                row["price"], "price"
            ),
            stock_quantity=to_int(
                row["stock_quantity"],
                "stock_quantity",
            ),
            is_active=to_bool(
                row["is_active"], "is_active"
            ),
        )

        db.add(product)
        db.flush()

        products_by_sku[sku] = product
        count("products", "inserted")

    return products_by_sku


def import_orders(db, data, users_by_email):
    orders_by_number = {}

    for row in data["orders.csv"]:
        order_number = required_value(
            row, "order_number", "orders.csv"
        )

        order = db.scalar(
            select(Order).where(
                Order.order_number == order_number
            )
        )

        if order:
            orders_by_number[order_number] = order
            count("orders", "skipped")
            continue

        email = required_value(
            row, "customer_email", "orders.csv"
        ).lower()

        user = users_by_email.get(email)

        if not user:
            raise ValueError(
                f"Order {order_number} references "
                f"unknown customer: {email}"
            )

        order = Order(
            order_number=order_number,
            user_id=user.id,
            status=required_value(
                row, "status", "orders.csv"
            ),
            payment_status=required_value(
                row, "payment_status", "orders.csv"
            ),
            payment_method=(
                row.get("payment_method") or None
            ),
            subtotal=to_decimal(
                row["subtotal"], "subtotal"
            ),
            shipping_fee=to_decimal(
                row["shipping_fee"], "shipping_fee"
            ),
            total_amount=to_decimal(
                row["total_amount"], "total_amount"
            ),
            shipping_address=(
                row.get("shipping_address") or None
            ),
            shipping_city=(
                row.get("shipping_city") or None
            ),
            shipping_state=(
                row.get("shipping_state") or None
            ),
            shipping_postal_code=(
                row.get("shipping_postal_code") or None
            ),
            shipping_country=(
                row.get("shipping_country") or None
            ),
            notes=row.get("notes") or None,
        )

        created_at = to_datetime(
            row.get("created_at"),
            "created_at",
        )

        if created_at:
            order.created_at = created_at

        db.add(order)
        db.flush()

        orders_by_number[order_number] = order
        count("orders", "inserted")

    return orders_by_number


def import_order_items(
    db,
    data,
    orders_by_number,
    products_by_sku,
):
    for row in data["order_items.csv"]:
        order_number = required_value(
            row, "order_number", "order_items.csv"
        )

        sku = required_value(
            row, "product_sku", "order_items.csv"
        )

        order = orders_by_number.get(order_number)
        product = products_by_sku.get(sku)

        if not order:
            raise ValueError(
                f"Unknown order in order_items.csv: "
                f"{order_number}"
            )

        if not product:
            raise ValueError(
                f"Unknown product SKU in order_items.csv: "
                f"{sku}"
            )

        quantity = to_int(
            row["quantity"], "quantity"
        )

        unit_price = to_decimal(
            row["unit_price"], "unit_price"
        )

        subtotal = to_decimal(
            row["subtotal"], "subtotal"
        )

        existing = db.scalar(
            select(OrderItem).where(
                OrderItem.order_id == order.id,
                OrderItem.product_id == product.id,
                OrderItem.quantity == quantity,
                OrderItem.unit_price == unit_price,
                OrderItem.subtotal == subtotal,
            )
        )

        if existing:
            count("order_items", "skipped")
            continue

        item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            unit_price=unit_price,
            subtotal=subtotal,
        )

        db.add(item)
        db.flush()

        count("order_items", "inserted")


def import_shipments(db, data, orders_by_number):
    shipments_by_tracking = {}

    for row in data["shipments.csv"]:
        order_number = required_value(
            row, "order_number", "shipments.csv"
        )

        order = orders_by_number.get(order_number)

        if not order:
            raise ValueError(
                f"Unknown order in shipments.csv: "
                f"{order_number}"
            )

        tracking_number = (
            row.get("tracking_number") or None
        )

        carrier = row.get("carrier") or None

        status = required_value(
            row, "status", "shipments.csv"
        )

        shipped_at = to_datetime(
            row.get("shipped_at"), "shipped_at"
        )

        estimated_at = to_datetime(
            row.get("estimated_delivery_at"),
            "estimated_delivery_at",
        )

        delivered_at = to_datetime(
            row.get("delivered_at"), "delivered_at"
        )

        if tracking_number:
            shipment = db.scalar(
                select(Shipment).where(
                    Shipment.tracking_number
                    == tracking_number
                )
            )

            if (
                shipment
                and shipment.order_id != order.id
            ):
                raise ValueError(
                    f"Tracking number {tracking_number} "
                    "belongs to another order."
                )

        else:
            shipment = db.scalar(
                select(Shipment).where(
                    Shipment.order_id == order.id,
                    Shipment.tracking_number.is_(None),
                    Shipment.carrier == carrier,
                    Shipment.status == status,
                    Shipment.shipped_at == shipped_at,
                    Shipment.estimated_delivery_at
                    == estimated_at,
                    Shipment.delivered_at == delivered_at,
                )
            )

        if shipment:
            if tracking_number:
                shipments_by_tracking[
                    tracking_number
                ] = shipment

            count("shipments", "skipped")
            continue

        shipment = Shipment(
            order_id=order.id,
            tracking_number=tracking_number,
            carrier=carrier,
            status=status,
            shipped_at=shipped_at,
            estimated_delivery_at=estimated_at,
            delivered_at=delivered_at,
        )

        db.add(shipment)
        db.flush()

        if tracking_number:
            shipments_by_tracking[
                tracking_number
            ] = shipment

        count("shipments", "inserted")

    # Include shipments that already existed in the DB.
    for shipment in db.scalars(
        select(Shipment)
    ).all():
        if shipment.tracking_number:
            shipments_by_tracking[
                shipment.tracking_number
            ] = shipment

    return shipments_by_tracking


def import_shipment_events(
    db,
    data,
    shipments_by_tracking,
):
    for row in data["shipment_events.csv"]:
        tracking_number = required_value(
            row,
            "tracking_number",
            "shipment_events.csv",
        )

        shipment = shipments_by_tracking.get(
            tracking_number
        )

        if not shipment:
            raise ValueError(
                f"No shipment found for tracking number: "
                f"{tracking_number}"
            )

        status = required_value(
            row, "status", "shipment_events.csv"
        )

        event_time = to_datetime(
            row["event_time"], "event_time"
        )

        if not event_time:
            raise ValueError(
                f"Missing event_time for {tracking_number}"
            )

        location = row.get("location") or None
        description = row.get("description") or None

        existing = db.scalar(
            select(ShipmentEvent).where(
                ShipmentEvent.shipment_id == shipment.id,
                ShipmentEvent.status == status,
                ShipmentEvent.event_time == event_time,
                ShipmentEvent.location == location,
                ShipmentEvent.description == description,
            )
        )

        if existing:
            count("shipment_events", "skipped")
            continue

        event = ShipmentEvent(
            shipment_id=shipment.id,
            status=status,
            location=location,
            description=description,
            event_time=event_time,
        )

        db.add(event)
        db.flush()

        count("shipment_events", "inserted")


def import_refunds(db, data, orders_by_number):
    for row in data["refunds.csv"]:
        order_number = required_value(
            row, "order_number", "refunds.csv"
        )

        order = orders_by_number.get(order_number)

        if not order:
            raise ValueError(
                f"Unknown order in refunds.csv: "
                f"{order_number}"
            )

        amount = to_decimal(
            row["amount"], "amount"
        )

        reason = required_value(
            row, "reason", "refunds.csv"
        )

        status = required_value(
            row, "status", "refunds.csv"
        )

        transaction_reference = (
            row.get("transaction_reference") or None
        )

        created_at = to_datetime(
            row.get("created_at"), "created_at"
        )

        if transaction_reference:
            existing = db.scalar(
                select(Refund).where(
                    Refund.transaction_reference
                    == transaction_reference
                )
            )

            if existing and (
                existing.order_id != order.id
                or existing.amount != amount
            ):
                raise ValueError(
                    f"Transaction reference "
                    f"{transaction_reference} belongs "
                    "to a different refund."
                )

        else:
            query = select(Refund).where(
                Refund.order_id == order.id,
                Refund.amount == amount,
                Refund.reason == reason,
                Refund.status == status,
                Refund.transaction_reference.is_(None),
            )

            if created_at:
                query = query.where(
                    Refund.created_at == created_at
                )

            existing = db.scalar(query)

        if existing:
            count("refunds", "skipped")
            continue

        refund = Refund(
            order_id=order.id,
            amount=amount,
            reason=reason,
            status=status,
            transaction_reference=transaction_reference,
        )

        if created_at:
            refund.created_at = created_at

        db.add(refund)
        db.flush()

        count("refunds", "inserted")


def print_summary():
    print("\n========== IMPORT SUMMARY ==========")

    for table, values in COUNTS.items():
        print(
            f"{table:18} "
            f"inserted: {values['inserted']:3} | "
            f"skipped: {values['skipped']:3}"
        )

    print("====================================")


def main():
    print("HELIX SUPPORT AI - CSV IMPORT")
    print(f"Data directory: {DATA_DIR}")

    data = validate_all_csv_files()

    print("\nStarting database transaction...")

    with SessionLocal.begin() as db:

        print("\n1. Importing users...")
        users = import_users(db, data)

        print("2. Importing customer profiles...")
        import_customers(db, data, users)

        print("3. Importing products...")
        products = import_products(db, data)

        print("4. Importing orders...")
        orders = import_orders(db, data, users)

        print("5. Importing order items...")
        import_order_items(
            db,
            data,
            orders,
            products,
        )

        print("6. Importing shipments...")
        shipments = import_shipments(
            db,
            data,
            orders,
        )

        print("7. Importing shipment events...")
        import_shipment_events(
            db,
            data,
            shipments,
        )

        print("8. Importing refunds...")
        import_refunds(
            db,
            data,
            orders,
        )

    # Reaching this point means the transaction committed.
    print_summary()
    print("\nCSV IMPORT COMPLETED SUCCESSFULLY.")


if __name__ == "__main__":
    try:
        main()

    except Exception as error:
        print("\nCSV IMPORT FAILED.")
        print(f"Reason: {error}")
        print("The database transaction was rolled back.")
        sys.exit(1)

