from decimal import Decimal
from django.test import TestCase, RequestFactory
from django.contrib.sessions.backends.db import SessionStore
from apps.catalog.models import Category, Product, ProductVariant
from .cart import Cart

def make_variant(name="Tote", price="20000", stock=10, sku="V-001"):
    cat, _ = Category.objects.get_or_create(name="Bags")
    p, _ = Product.objects.get_or_create(name=name, defaults={"category": cat, "base_price": Decimal(price), "is_active": True})
    return ProductVariant.objects.create(product=p, sku=sku, stock_quantity=stock)

class CartTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.variant = make_variant()

    def _make_request(self):
        request = self.factory.get("/")
        request.session = SessionStore()
        return request

    def test_add_item(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.variant, quantity=2)
        self.assertEqual(len(cart), 2)

    def test_subtotal(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.variant, quantity=3)
        self.assertEqual(cart.subtotal, Decimal("60000"))

    def test_remove_item(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.variant)
        cart.remove(self.variant.pk)
        self.assertTrue(cart.is_empty)

    def test_cannot_exceed_stock(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.variant, quantity=99)
        self.assertEqual(list(cart)[0]["qty"], self.variant.stock_quantity)

    def test_clear_empties_cart(self):
        request = self._make_request()
        cart = Cart(request)
        cart.add(self.variant)
        cart.clear()
        self.assertTrue(cart.is_empty)
