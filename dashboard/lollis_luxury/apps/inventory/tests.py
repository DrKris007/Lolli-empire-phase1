from decimal import Decimal

from django.test import TestCase

from apps.catalog.models import Category, Product, ProductVariant

from .models import StockMovement
from .services import InsufficientStock, adjust_stock, get_low_stock_variants

Type = StockMovement.MovementType


class AdjustStockTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name="Slippers")
        product = Product.objects.create(name="Velvet Slide", category=category, base_price=Decimal("8000"))
        self.variant = ProductVariant.objects.create(
            product=product, sku="VS-40", size="40", stock_quantity=5, low_stock_threshold=2
        )

    def test_receiving_stock_increases_quantity_and_logs_movement(self):
        movement = adjust_stock(variant_id=self.variant.pk, quantity_change=10, movement_type=Type.PURCHASE)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 15)
        self.assertEqual(movement.stock_after, 15)
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_sale_reduces_stock(self):
        adjust_stock(variant_id=self.variant.pk, quantity_change=-3, movement_type=Type.SALE, reference="LLE-TEST")
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 2)

    def test_cannot_oversell(self):
        with self.assertRaises(InsufficientStock):
            adjust_stock(variant_id=self.variant.pk, quantity_change=-6, movement_type=Type.SALE)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 5)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_zero_change_is_rejected(self):
        with self.assertRaises(ValueError):
            adjust_stock(variant_id=self.variant.pk, quantity_change=0, movement_type=Type.ADJUSTMENT)

    def test_low_stock_list(self):
        self.assertEqual(list(get_low_stock_variants()), [])
        adjust_stock(variant_id=self.variant.pk, quantity_change=-3, movement_type=Type.SALE)
        self.assertEqual(list(get_low_stock_variants()), [self.variant])
