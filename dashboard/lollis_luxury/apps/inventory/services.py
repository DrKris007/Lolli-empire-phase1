from django.db import transaction
from django.db.models import F

from apps.catalog.models import ProductVariant

from .models import StockMovement


class InsufficientStock(Exception):
    def __init__(self, variant, requested, available):
        self.variant = variant
        self.requested = requested
        self.available = available
        super().__init__(
            f"Not enough stock for {variant.sku}: requested {requested}, available {available}."
        )


@transaction.atomic
def adjust_stock(*, variant_id, quantity_change, movement_type, user=None, reference="", note=""):
    """
    The ONLY supported way to change stock.

    Locks the variant row so two simultaneous orders cannot both take the last
    item, refuses to go below zero, and writes a StockMovement record.
    """
    if quantity_change == 0:
        raise ValueError("quantity_change cannot be zero.")

    variant = ProductVariant.objects.select_for_update().get(pk=variant_id)
    new_quantity = variant.stock_quantity + quantity_change
    if new_quantity < 0:
        raise InsufficientStock(variant, -quantity_change, variant.stock_quantity)

    variant.stock_quantity = new_quantity
    variant.save(update_fields=["stock_quantity"])

    return StockMovement.objects.create(
        variant=variant,
        movement_type=movement_type,
        quantity_change=quantity_change,
        stock_after=new_quantity,
        reference=reference,
        note=note,
        created_by=user,
    )


def get_low_stock_variants():
    """Active variants at or below their low-stock threshold, lowest first."""
    return (
        ProductVariant.objects.filter(
            is_active=True, product__is_active=True, stock_quantity__lte=F("low_stock_threshold")
        )
        .select_related("product")
        .order_by("stock_quantity", "product__name")
    )
