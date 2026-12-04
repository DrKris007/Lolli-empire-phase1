from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Category


class HomePageTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)


class UniqueSlugifyTests(TestCase):
    def test_duplicate_names_get_distinct_slugs(self):
        first = Category.objects.create(name="Bags")
        second = Category.objects.create(name="Bags!")
        self.assertEqual(first.slug, "bags")
        self.assertEqual(second.slug, "bags-2")
