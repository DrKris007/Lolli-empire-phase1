from decimal import Decimal
from django.test import TestCase, RequestFactory
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore

from apps.catalog.models import Category, Product, ProductVariant
from apps.customers.models import Customer
from apps.cart.cart import Cart
from .models import Order, OrderItem, Payment
from .services import CheckoutError, create_order_from_cart, record_payment, update_order_status

User = get_user_model()
PASSWORD = "Str0ng-pass!word"


def make_variant(name="Tote", price="20000", stock=5, sku="V-TEST-01"):
    cat, _ = Category.objects.get_or_create(name="Bags")
    p, _ = Product.objects.get_or_create(name=name, defaults={"category": cat, "base_price": Decimal(price), "is_active": True})
    return ProductVariant.objects.create(product=p, sku=sku, stock_quantity=stock)


def make_cart_with_item(variant, qty=2):
    factory = RequestFactory()
    request = factory.get("/")
    request.session = SessionStore()
    cart = Cart(request)
    cart.add(variant, quantity=qty)
    return cart


class CreateOrderServiceTests(TestCase):
    def setUp(self):
        self.variant = make_variant()
        self.customer = Customer.objects.create(full_name="Ada", phone="08011111111")
        self.delivery = {"name": "Ada", "phone": "08011111111", "address": "1 Main St", "city": "Lagos", "state": "Lagos"}

    def test_order_created_and_stock_deducted(self):
        cart = make_cart_with_item(self.variant, qty=2)
        order = create_order_from_cart(cart=cart, customer=self.customer, delivery_data=self.delivery)
        self.assertIsNotNone(order.pk)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 3)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.total, Decimal("40000"))

    def test_cart_cleared_after_order(self):
        cart = make_cart_with_item(self.variant, qty=1)
        create_order_from_cart(cart=cart, customer=self.customer, delivery_data=self.delivery)
        self.assertTrue(cart.is_empty)

    def test_oversold_raises_checkout_error_and_rolls_back(self):
        cart = make_cart_with_item(self.variant, qty=10)
        with self.assertRaises(CheckoutError):
            create_order_from_cart(cart=cart, customer=self.customer, delivery_data=self.delivery)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 5)
        self.assertEqual(Order.objects.count(), 0)

    def test_empty_cart_raises_checkout_error(self):
        factory = RequestFactory()
        request = factory.get("/")
        request.session = SessionStore()
        empty_cart = Cart(request)
        with self.assertRaises(CheckoutError):
            create_order_from_cart(cart=empty_cart, customer=self.customer, delivery_data=self.delivery)

    def test_status_history_logged(self):
        cart = make_cart_with_item(self.variant)
        order = create_order_from_cart(cart=cart, customer=self.customer, delivery_data=self.delivery)
        self.assertEqual(order.status_history.count(), 1)


class UpdateOrderStatusTests(TestCase):
    def setUp(self):
        self.variant = make_variant(sku="V-TEST-02")
        self.customer = Customer.objects.create(full_name="Bola", phone="08022222222")
        cart = make_cart_with_item(self.variant, qty=1)
        self.order = create_order_from_cart(
            cart=cart, customer=self.customer,
            delivery_data={"name": "Bola", "phone": "08022222222", "address": "2 St", "city": "Abuja", "state": "FCT"}
        )

    def test_status_change_logged(self):
        update_order_status(order=self.order, new_status=Order.Status.CONFIRMED)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CONFIRMED)
        self.assertEqual(self.order.status_history.count(), 2)

    def test_no_duplicate_history_for_same_status(self):
        update_order_status(order=self.order, new_status=Order.Status.PENDING)
        self.assertEqual(self.order.status_history.count(), 1)


class RecordPaymentTests(TestCase):
    def setUp(self):
        self.variant = make_variant(sku="V-TEST-03")
        self.customer = Customer.objects.create(full_name="Chioma", phone="08033333333")
        cart = make_cart_with_item(self.variant, qty=1)
        self.order = create_order_from_cart(
            cart=cart, customer=self.customer,
            delivery_data={"name": "Chioma", "phone": "08033333333", "address": "3 St", "city": "PH", "state": "Rivers"}
        )

    def test_partial_payment_sets_partial_status(self):
        record_payment(order=self.order, amount=Decimal("10000"), method=Payment.Method.CASH)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PARTIAL)

    def test_full_payment_sets_paid_status(self):
        record_payment(order=self.order, amount=self.order.total, method=Payment.Method.BANK_TRANSFER)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, Order.PaymentStatus.PAID)


class CheckoutViewTests(TestCase):
    def setUp(self):
        self.variant = make_variant(sku="V-TEST-04", stock=10)

    def _add_to_session_cart(self, qty=1):
        session = self.client.session
        session["cart"] = {
            str(self.variant.pk): {
                "qty": qty, "price": str(self.variant.price),
                "name": self.variant.product.name, "variant": self.variant.display_name,
                "sku": self.variant.sku, "slug": self.variant.product.slug,
            }
        }
        session.save()

    def test_checkout_page_loads_with_cart(self):
        self._add_to_session_cart()
        self.assertEqual(self.client.get(reverse("orders:checkout")).status_code, 200)

    def test_empty_cart_redirects_from_checkout(self):
        resp = self.client.get(reverse("orders:checkout"))
        self.assertRedirects(resp, reverse("cart:detail"))

    def test_valid_checkout_creates_order_and_redirects(self):
        self._add_to_session_cart(qty=2)
        data = {
            "full_name": "Test Customer", "phone": "08099999999",
            "address": "5 Test St", "city": "Lagos", "state": "Lagos",
            "email": "", "notes": "",
        }
        resp = self.client.post(reverse("orders:checkout"), data)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertRedirects(resp, reverse("orders:confirmation", kwargs={"order_number": order.order_number}))


class StaffOrderAccessTests(TestCase):
    def setUp(self):
        self.url = reverse("orders:staff_order_list")
        self.sales = User.objects.create_user("sales1", password=PASSWORD, role=User.Role.SALES)
        self.inventory = User.objects.create_user("inv1", password=PASSWORD, role=User.Role.INVENTORY)
        self.shopper = User.objects.create_user("shop1", password=PASSWORD)

    def test_sales_staff_can_access_orders(self):
        self.client.login(username="sales1", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_inventory_staff_cannot_access_orders(self):
        self.client.login(username="inv1", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_customer_cannot_access_orders(self):
        self.client.login(username="shop1", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)
