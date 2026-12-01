from django.contrib import admin

from .models import Order, OrderItem, OrderStatusHistory, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


class StatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ("old_status", "new_status", "changed_by", "changed_at")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "source", "status", "payment_status", "total", "created_at")
    list_filter = ("status", "payment_status", "source")
    search_fields = ("order_number", "customer__full_name", "customer__phone")
    readonly_fields = ("order_number",)
    inlines = [OrderItemInline, PaymentInline, StatusHistoryInline]
