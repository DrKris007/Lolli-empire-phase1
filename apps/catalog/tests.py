from decimal import Decimal

from django.test import TestCase

from .models import Category, Product, ProductVariant


class CatalogModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Bags")
        self.product = Product.objects.create(
            name="Classic Tote", category=self.category, base_price=Decimal("25000.00")
        )

    def test_slug_is_generated(self):
        self.assertEqual(self.product.slug, "classic-tote")

    def test_variant_uses_base_price_by_default(self):
        variant = ProductVariant.objects.create(product=self.product, sku="TOTE-BLK", color="Black")
        self.assertEqual(variant.price, Decimal("25000.00"))

    def test_variant_price_override(self):
        variant = ProductVariant.objects.create(
            product=self.product, sku="TOTE-RED", color="Red", price_override=Decimal("27000.00")
        )
        self.assertEqual(variant.price, Decimal("27000.00"))

    def test_low_stock_flag(self):
        variant = ProductVariant.objects.create(
            product=self.product, sku="TOTE-TAN", color="Tan", stock_quantity=2, low_stock_threshold=3
        )
        self.assertTrue(variant.is_low_stock)
        self.assertTrue(variant.in_stock)

    def test_display_name_falls_back_to_standard(self):
        variant = ProductVariant.objects.create(product=self.product, sku="TOTE-STD")
        self.assertEqual(variant.display_name, "Standard")
