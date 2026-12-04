from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Address, Customer


class CustomerTests(TestCase):
    def test_phone_must_be_unique(self):
        Customer.objects.create(full_name="Ada", phone="08011111111")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Customer.objects.create(full_name="Ada Again", phone="08011111111")

    def test_only_one_default_address(self):
        customer = Customer.objects.create(full_name="Ada", phone="08011111111")
        first = Address.objects.create(
            customer=customer, street="1 Main St", city="Lagos", state="Lagos", is_default=True
        )
        second = Address.objects.create(
            customer=customer, street="2 Side St", city="Lagos", state="Lagos", is_default=True
        )
        first.refresh_from_db()
        self.assertFalse(first.is_default)
        self.assertTrue(second.is_default)
