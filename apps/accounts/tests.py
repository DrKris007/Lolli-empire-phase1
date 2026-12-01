from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "Str0ng-pass!word"


class UserRoleTests(TestCase):
    def test_superuser_defaults_to_owner(self):
        user = User.objects.create_superuser("boss", "boss@example.com", PASSWORD)
        self.assertEqual(user.role, User.Role.OWNER)
        self.assertTrue(user.is_staff)

    def test_has_role(self):
        sales = User.objects.create_user("sally", password=PASSWORD, role=User.Role.SALES)
        self.assertTrue(sales.has_role(User.Role.SALES, User.Role.MANAGER))
        self.assertFalse(sales.has_role(User.Role.OWNER))

    def test_customer_is_not_staff_member(self):
        shopper = User.objects.create_user("shopper", password=PASSWORD)
        self.assertFalse(shopper.is_staff_member)

    def test_only_owner_gets_admin_site_flag(self):
        manager = User.objects.create_user("mary", password=PASSWORD, role=User.Role.MANAGER)
        self.assertFalse(manager.is_staff)


class DashboardAccessTests(TestCase):
    def setUp(self):
        self.url = reverse("dashboard:home")
        self.sales = User.objects.create_user("sally", password=PASSWORD, role=User.Role.SALES)
        self.shopper = User.objects.create_user("shopper", password=PASSWORD)

    def test_anonymous_user_is_sent_to_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.url}")

    def test_customer_gets_403(self):
        self.client.login(username="shopper", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_staff_can_open_dashboard(self):
        self.client.login(username="sally", password=PASSWORD)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_staff_login_lands_on_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "sally", "password": PASSWORD}
        )
        self.assertRedirects(response, self.url)

    def test_wrong_password_shows_error(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "sally", "password": "nope"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "alert-danger")
