"""
All order creation and status-change logic lives here.
Views call these functions; they never touch models directly.
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.inventory.models import StockMovement
from apps.inventory.services import InsufficientStock, adjust_stock

from .models import Order, OrderItem, OrderStatusHistory, Payment


class CheckoutError(Exception):
    pass


@transaction.atomic
def create_order_from_cart(*, cart, customer, delivery_data, source=Order.Source.ONLINE, created_by=None):
    """
    Convert a Cart into a saved Order.
    Deducts stock for every item (using select_for_update via adjust_stock).
    Raises CheckoutError if any item is out of stock.
    """
    if cart.is_empty:
        raise CheckoutError("Your cart is empty.")

    subtotal = cart.subtotal
    delivery_fee = Decimal("0.00")
    total = subtotal + delivery_fee

    order = Order.objects.create(
        customer=customer,
        source=source,
        status=Order.Status.PENDING,
        payment_status=Order.PaymentStatus.UNPAID,
        delivery_name=delivery_data.get("name", customer.full_name),
        delivery_phone=delivery_data.get("phone", customer.phone),
        delivery_address=delivery_data.get("address", ""),
        delivery_city=delivery_data.get("city", ""),
        delivery_state=delivery_data.get("state", ""),
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total=total,
        created_by=created_by,
    )

    stock_errors = []
    for item in cart:
        variant = item["variant"]
        try:
            adjust_stock(
                variant_id=variant.pk,
                quantity_change=-item["qty"],
                movement_type=StockMovement.MovementType.SALE,
                reference=order.order_number,
                user=created_by,
            )
        except InsufficientStock:
            stock_errors.append(
                f"{item['name']} ({item['variant_label']}): only {variant.stock_quantity} left."
            )
            continue

        OrderItem.objects.create(
            order=order,
            variant=variant,
            product_name=item["name"],
            unit_price=item["price"],
            quantity=item["qty"],
        )

    if stock_errors:
        # Roll back the entire order — transaction.atomic handles this
        raise CheckoutError(
            "Some items ran out of stock before your order was confirmed:\n" + "\n".join(stock_errors)
        )

    OrderStatusHistory.objects.create(
        order=order, old_status="", new_status=order.status, changed_by=created_by
    )

    cart.clear()
    return order


@transaction.atomic
def update_order_status(*, order, new_status, changed_by=None):
    if order.status == new_status:
        return
    old_status = order.status
    order.status = new_status
    order.save(update_fields=["status"])
    OrderStatusHistory.objects.create(
        order=order, old_status=old_status, new_status=new_status, changed_by=changed_by
    )


@transaction.atomic
def record_payment(*, order, amount, method, reference="", recorded_by=None):
    payment = Payment.objects.create(
        order=order,
        amount=amount,
        method=method,
        reference=reference,
        recorded_by=recorded_by,
        paid_at=timezone.now(),
    )
    paid_total = sum(p.amount for p in order.payments.all())
    if paid_total >= order.total:
        order.payment_status = Order.PaymentStatus.PAID
    elif paid_total > 0:
        order.payment_status = Order.PaymentStatus.PARTIAL
    order.save(update_fields=["payment_status"])
    return payment
