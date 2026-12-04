from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models


class UserManager(DjangoUserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Anyone created with `createsuperuser` is the business owner.
        extra_fields.setdefault("role", User.Role.OWNER)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner / Administrator"
        MANAGER = "manager", "Manager"
        SALES = "sales", "Sales staff"
        INVENTORY = "inventory", "Inventory staff"
        CUSTOMER = "customer", "Customer"

    STAFF_ROLES = (Role.OWNER, Role.MANAGER, Role.SALES, Role.INVENTORY)

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=20, blank=True)

    objects = UserManager()

    def save(self, *args, **kwargs):
        # Only the owner may enter the Django admin site.
        if self.role == self.Role.OWNER:
            self.is_staff = True
        super().save(*args, **kwargs)

    @property
    def is_staff_member(self):
        """True for anyone who works for the business (not a shopper)."""
        return self.is_superuser or self.role in self.STAFF_ROLES

    def has_role(self, *roles):
        return self.is_superuser or self.role in roles

    def __str__(self):
        return self.get_full_name() or self.username
