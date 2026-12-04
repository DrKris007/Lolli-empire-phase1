from django.contrib import admin

from .models import StockMovement


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    """Read-only: the audit trail must not be edited by hand."""

    list_display = (
        "created_at", "variant", "movement_type", "quantity_change", "stock_after", "reference", "created_by",
    )
    list_filter = ("movement_type",)
    search_fields = ("variant__sku", "reference")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
