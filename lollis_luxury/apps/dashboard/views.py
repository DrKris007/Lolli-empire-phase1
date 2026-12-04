from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.catalog.models import Product
from apps.core.mixins import RoleRequiredMixin
from apps.customers.models import Customer
from apps.inventory.services import get_low_stock_variants
from apps.orders.models import Order


class DashboardHomeView(RoleRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"
    allowed_roles = (User.Role.OWNER, User.Role.MANAGER, User.Role.SALES, User.Role.INVENTORY)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        low_stock = get_low_stock_variants()
        context.update(
            product_count=Product.objects.filter(is_active=True).count(),
            low_stock_count=low_stock.count(),
            low_stock_variants=low_stock[:8],
            open_order_count=Order.objects.exclude(
                status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED]
            ).count(),
            customer_count=Customer.objects.count(),
        )
        return context
