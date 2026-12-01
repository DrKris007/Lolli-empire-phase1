import re
from decimal import Decimal

from django.test import TestCase

from apps.catalog.models import Category, Product, ProductVariant
from apps.customers.models import Customer

from .models import Order, OrderItem


class OrderModelTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(full_name="Ada", phone="08011111111")
        category = Category.objects.create(name="Bags")
        product = Product.objects.create(name="Tote", category=category, base_price=Decimal("25000"))
        self.variant = ProductVariant.objects.create(product=product, sku="TOTE-1", stock_quantity=5)

    def test_order_number_format(self):
        order = Order.objects.create(customer=self.customer)
        self.assertRegex(order.order_number, r"^LLE-\d{6}-[A-Z0-9]{4}$")

    def test_order_numbers_are_unique(self):
        numbers = {Order.objects.create(customer=self.customer).order_number for _ in range(20)}
        self.assertEqual(len(numbers), 20)

    def test_line_total(self):
        order = Order.objects.create(customer=self.customer)
        item = OrderItem.objects.create(
            order=order, variant=self.variant, product_name="Tote", unit_price=Decimal("25000"), quantity=2
        )
        self.assertEqual(item.line_total, Decimal("50000"))
