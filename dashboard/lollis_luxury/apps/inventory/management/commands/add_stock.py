from django.core.management.base import BaseCommand, CommandError

from apps.catalog.models import ProductVariant
from apps.inventory.models import StockMovement
from apps.inventory.services import InsufficientStock, adjust_stock


class Command(BaseCommand):
    help = "Add (or remove, with a negative number) stock for a SKU. Temporary until Phase 4 screens exist."

    def add_arguments(self, parser):
        parser.add_argument("sku")
        parser.add_argument("quantity", type=int)
        parser.add_argument("--note", default="Added via command line")

    def handle(self, *args, **options):
        try:
            variant = ProductVariant.objects.get(sku=options["sku"])
        except ProductVariant.DoesNotExist:
            raise CommandError(f"No variant with SKU {options['sku']!r}.")

        quantity = options["quantity"]
        if quantity == 0:
            raise CommandError("Quantity cannot be zero.")

        movement_type = (
            StockMovement.MovementType.PURCHASE if quantity > 0
            else StockMovement.MovementType.ADJUSTMENT
        )
        try:
            movement = adjust_stock(
                variant_id=variant.pk,
                quantity_change=quantity,
                movement_type=movement_type,
                note=options["note"],
            )
        except InsufficientStock as exc:
            raise CommandError(str(exc))

        self.stdout.write(self.style.SUCCESS(f"{variant.sku}: stock is now {movement.stock_after}."))
