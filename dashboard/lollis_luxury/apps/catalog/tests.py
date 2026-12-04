from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, ProductImage, ProductVariant

User = get_user_model()
PASSWORD = "Str0ng-pass!word"


def make_product(name="Classic Tote", price="25000.00", active=True, featured=False):
    cat, _ = Category.objects.get_or_create(name="Bags")
    p = Product.objects.create(
        name=name, category=cat, base_price=Decimal(price),
        is_active=active, is_featured=featured,
    )
    ProductVariant.objects.create(product=p, sku=f"SKU-{p.pk}", stock_quantity=5)
    return p


# ── Storefront ──────────────────────────────────────────────────────────────

class StorefrontHomeTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse("catalog:home"))
        self.assertEqual(response.status_code, 200)

    def test_featured_products_appear_on_home(self):
        featured = make_product("Featured Bag", featured=True)
        make_product("Plain Bag", featured=False)
        response = self.client.get(reverse("catalog:home"))
        self.assertContains(response, "Featured Bag")
        self.assertNotContains(response, "Plain Bag")

    def test_inactive_products_not_shown(self):
        make_product("Hidden Bag", active=False, featured=True)
        response = self.client.get(reverse("catalog:home"))
        self.assertNotContains(response, "Hidden Bag")


class ProductListTests(TestCase):
    def setUp(self):
        self.url = reverse("catalog:product_list")
        make_product("Red Tote")
        make_product("Blue Slipper")

    def test_product_list_loads(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_all_active_products_shown(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Red Tote")
        self.assertContains(response, "Blue Slipper")

    def test_search_by_name(self):
        response = self.client.get(self.url, {"q": "Red"})
        self.assertContains(response, "Red Tote")
        self.assertNotContains(response, "Blue Slipper")

    def test_filter_by_category(self):
        other_cat = Category.objects.create(name="Slippers")
        p = Product.objects.create(name="Velvet Slide", category=other_cat, base_price=Decimal("8000"), is_active=True)
        ProductVariant.objects.create(product=p, sku="VS-1", stock_quantity=3)
        bags_cat = Category.objects.get(name="Bags")
        response = self.client.get(self.url, {"category": bags_cat.pk})
        self.assertContains(response, "Red Tote")
        self.assertNotContains(response, "Velvet Slide")

    def test_filter_by_max_price(self):
        make_product("Cheap Bag", price="5000.00")
        make_product("Expensive Bag", price="80000.00")
        response = self.client.get(self.url, {"max_price": "10000"})
        self.assertContains(response, "Cheap Bag")
        self.assertNotContains(response, "Expensive Bag")

    def test_inactive_product_excluded_from_list(self):
        make_product("Ghost Bag", active=False)
        response = self.client.get(self.url)
        self.assertNotContains(response, "Ghost Bag")


class ProductDetailTests(TestCase):
    def setUp(self):
        self.product = make_product("Detail Test Bag")

    def test_detail_page_loads(self):
        url = reverse("catalog:product_detail", kwargs={"slug": self.product.slug})
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_inactive_product_returns_404(self):
        self.product.is_active = False
        self.product.save()
        url = reverse("catalog:product_detail", kwargs={"slug": self.product.slug})
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_detail_shows_whatsapp_button_when_number_configured(self):
        with self.settings(WHATSAPP_NUMBER="2348012345678"):
            url = reverse("catalog:product_detail", kwargs={"slug": self.product.slug})
            response = self.client.get(url)
            self.assertContains(response, "wa.me")

    def test_detail_no_whatsapp_button_when_number_blank(self):
        with self.settings(WHATSAPP_NUMBER=""):
            url = reverse("catalog:product_detail", kwargs={"slug": self.product.slug})
            response = self.client.get(url)
            self.assertNotContains(response, "wa.me")


class CategoryDetailTests(TestCase):
    def test_category_page_shows_only_its_products(self):
        bags = Category.objects.create(name="TestBags")
        slip = Category.objects.create(name="TestSlippers")
        p1 = Product.objects.create(name="Tote", category=bags, base_price=Decimal("20000"), is_active=True)
        p2 = Product.objects.create(name="Slide", category=slip, base_price=Decimal("8000"), is_active=True)
        ProductVariant.objects.create(product=p1, sku="TB-1", stock_quantity=5)
        ProductVariant.objects.create(product=p2, sku="TS-1", stock_quantity=3)
        response = self.client.get(reverse("catalog:category_detail", kwargs={"slug": bags.slug}))
        self.assertContains(response, "Tote")
        self.assertNotContains(response, "Slide")


# ── Staff product screens ───────────────────────────────────────────────────

class StaffProductListAccessTests(TestCase):
    def setUp(self):
        self.url = reverse("catalog:staff_product_list")
        self.inventory = User.objects.create_user("inv", password=PASSWORD, role=User.Role.INVENTORY)
        self.shopper = User.objects.create_user("shop", password=PASSWORD)

    def test_anonymous_redirected_to_login(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("login", resp["Location"])

    def test_customer_gets_403(self):
        self.client.login(username="shop", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_inventory_staff_can_access(self):
        self.client.login(username="inv", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_search_filters_product_list(self):
        make_product("Velvet Clutch")
        make_product("Straw Tote")
        self.client.login(username="inv", password=PASSWORD)
        resp = self.client.get(self.url, {"q": "Velvet"})
        self.assertContains(resp, "Velvet Clutch")
        self.assertNotContains(resp, "Straw Tote")


class StaffProductCreateTests(TestCase):
    def setUp(self):
        self.url = reverse("catalog:staff_product_add")
        self.staff = User.objects.create_user("inv", password=PASSWORD, role=User.Role.INVENTORY)
        self.client.login(username="inv", password=PASSWORD)
        self.category = Category.objects.create(name="Bags")

    def test_create_product_form_loads(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_create_product_saves_and_redirects(self):
        data = {
            "name": "New Bag",
            "category": self.category.pk,
            "base_price": "15000.00",
            "description": "A test bag",
            "is_active": True,
            "is_featured": False,
            # variant formset
            "variants-TOTAL_FORMS": "1",
            "variants-INITIAL_FORMS": "0",
            "variants-MIN_NUM_FORMS": "1",
            "variants-MAX_NUM_FORMS": "1000",
            "variants-0-sku": "NEW-BAG-001",
            "variants-0-color": "Black",
            "variants-0-size": "",
            "variants-0-price_override": "",
            "variants-0-low_stock_threshold": "3",
            "variants-0-is_active": True,
            # image formset
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        }
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("catalog:staff_product_list"))
        self.assertTrue(Product.objects.filter(name="New Bag").exists())
        self.assertTrue(ProductVariant.objects.filter(sku="NEW-BAG-001").exists())

    def test_missing_sku_shows_error(self):
        data = {
            "name": "No SKU Bag",
            "category": self.category.pk,
            "base_price": "15000.00",
            "is_active": True,
            "is_featured": False,
            "variants-TOTAL_FORMS": "1",
            "variants-INITIAL_FORMS": "0",
            "variants-MIN_NUM_FORMS": "1",
            "variants-MAX_NUM_FORMS": "1000",
            "variants-0-sku": "",  # intentionally blank
            "variants-0-low_stock_threshold": "3",
            "variants-0-is_active": True,
            "images-TOTAL_FORMS": "0",
            "images-INITIAL_FORMS": "0",
            "images-MIN_NUM_FORMS": "0",
            "images-MAX_NUM_FORMS": "1000",
        }
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(name="No SKU Bag").exists())


class StaffCategoryTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user("mgr", password=PASSWORD, role=User.Role.MANAGER)
        self.client.login(username="mgr", password=PASSWORD)

    def test_category_list_loads(self):
        self.assertEqual(self.client.get(reverse("catalog:staff_category_list")).status_code, 200)

    def test_add_category(self):
        resp = self.client.post(reverse("catalog:staff_category_add"), {"name": "Clutches", "is_active": True})
        self.assertRedirects(resp, reverse("catalog:staff_category_list"))
        self.assertTrue(Category.objects.filter(name="Clutches").exists())

    def test_edit_category(self):
        cat = Category.objects.create(name="OldName")
        resp = self.client.post(
            reverse("catalog:staff_category_edit", kwargs={"pk": cat.pk}),
            {"name": "NewName", "is_active": True},
        )
        self.assertRedirects(resp, reverse("catalog:staff_category_list"))
        cat.refresh_from_db()
        self.assertEqual(cat.name, "NewName")
