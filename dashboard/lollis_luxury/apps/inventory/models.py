from django.conf import settings
from django.db import models


class StockMovement(models.Model):
    """Append-only audit trail: one row for every change to a variant's stock."""

    class MovementType(models.TextChoices):
        PURCHASE = "purchase", "Stock received"
        SALE = "sale", "Sale"
        RETURN = "return", "Return / cancellation"
        ADJUSTMENT = "adjustment", "Manual adjustment"

    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="movements"
    )
    movement_type = models.CharField(max_length=20, choices=MovementType.choices)
    quantity_change = models.IntegerField(help_text="Positive adds stock, negative removes it.")
    stock_after = models.PositiveIntegerField()
    reference = models.CharField(max_length=100, blank=True, help_text="e.g. order number")
    note = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(quantity_change=0), name="movement_change_not_zero"
            ),
        ]

    def __str__(self):
        return f"{self.variant.sku}: {self.quantity_change:+d} ({self.get_movement_type_display()})"
