from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import DetailView, ListView, TemplateView

from apps.accounts.models import User
from apps.cart.cart import Cart
from apps.core.mixins import RoleRequiredMixin
from apps.customers.models import Customer

from .forms import CheckoutForm, OrderStatusForm, PaymentForm
from .models import Order, Payment
from .services import CheckoutError, create_order_from_cart, record_payment, update_order_status

STAFF_ORDER_ROLES = (User.Role.OWNER, User.Role.MANAGER, User.Role.SALES)


# ── Customer-facing ───────────────────────────────────────────────────────────

def checkout(request):
    cart = Cart(request)
    if cart.is_empty:
        messages.warning(request, "Your cart is empty.")
        return redirect("cart:detail")

    initial = {}
    if request.user.is_authenticated:
        u = request.user
        initial = {"full_name": u.get_full_name(), "phone": u.phone, "email": u.email}
        try:
            cust = u.customer_profile
            initial["full_name"] = cust.full_name
            initial["phone"] = cust.phone
            initial["email"] = cust.email
            default_addr = cust.addresses.filter(is_default=True).first() or cust.addresses.first()
            if default_addr:
                initial.update({"address": default_addr.street, "city": default_addr.city, "state": default_addr.state})
        except Customer.DoesNotExist:
            pass

    if request.method == "POST":
        form = CheckoutForm(request.POST, initial=initial)
        if form.is_valid():
            cd = form.cleaned_data
            # Find or create Customer record by phone
            customer, _ = Customer.objects.get_or_create(
                phone=cd["phone"],
                defaults={"full_name": cd["full_name"], "email": cd.get("email", "")},
            )
            customer.full_name = cd["full_name"]
            if cd.get("email"):
                customer.email = cd["email"]
            customer.save()

            # Link to user account if logged in and not already linked
            if request.user.is_authenticated and not hasattr(request.user, "customer_profile"):
                customer.user = request.user
                customer.save(update_fields=["user"])

            delivery_data = {
                "name": cd["full_name"],
                "phone": cd["phone"],
                "address": cd["address"],
                "city": cd["city"],
                "state": cd["state"],
            }
            try:
                order = create_order_from_cart(
                    cart=cart,
                    customer=customer,
                    delivery_data=delivery_data,
                    source=Order.Source.ONLINE,
                )
                if cd.get("notes"):
                    order.notes = cd["notes"]
                    order.save(update_fields=["notes"])
                return redirect("orders:confirmation", order_number=order.order_number)
            except CheckoutError as e:
                messages.error(request, str(e))
    else:
        form = CheckoutForm(initial=initial)

    return render(request, "orders/checkout.html", {"form": form, "cart": cart})


def order_confirmation(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    return render(request, "orders/confirmation.html", {"order": order})


@login_required
def my_orders(request):
    try:
        customer = request.user.customer_profile
        orders = customer.orders.order_by("-created_at")
    except Customer.DoesNotExist:
        orders = Order.objects.none()
    return render(request, "orders/my_orders.html", {"orders": orders})


@login_required
def my_order_detail(request, order_number):
    try:
        customer = request.user.customer_profile
    except Customer.DoesNotExist:
        return redirect("orders:my_orders")
    order = get_object_or_404(Order, order_number=order_number, customer=customer)
    return render(request, "orders/my_order_detail.html", {"order": order})


# ── Staff ─────────────────────────────────────────────────────────────────────

class StaffOrderListView(RoleRequiredMixin, ListView):
    template_name = "dashboard/orders/list.html"
    context_object_name = "orders"
    paginate_by = 25
    allowed_roles = STAFF_ORDER_ROLES

    def get_queryset(self):
        qs = Order.objects.select_related("customer").order_by("-created_at")
        q = self.request.GET.get("q", "").strip()
        status = self.request.GET.get("status", "")
        payment = self.request.GET.get("payment", "")
        if q:
            qs = qs.filter(
                Q(order_number__icontains=q)
                | Q(customer__full_name__icontains=q)
                | Q(customer__phone__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        if payment:
            qs = qs.filter(payment_status=payment)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["q"] = self.request.GET.get("q", "")
        ctx["status"] = self.request.GET.get("status", "")
        ctx["payment"] = self.request.GET.get("payment", "")
        ctx["status_choices"] = Order.Status.choices
        ctx["payment_choices"] = Order.PaymentStatus.choices
        return ctx


class StaffOrderDetailView(RoleRequiredMixin, TemplateView):
    template_name = "dashboard/orders/detail.html"
    allowed_roles = STAFF_ORDER_ROLES

    def get_order(self):
        return get_object_or_404(Order, order_number=self.kwargs["order_number"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        order = self.get_order()
        ctx["order"] = order
        ctx["status_form"] = OrderStatusForm(instance=order)
        ctx["payment_form"] = PaymentForm(initial={"amount": order.total - sum(p.amount for p in order.payments.all())})
        ctx["history"] = order.status_history.all()
        return ctx

    def post(self, request, *args, **kwargs):
        order = self.get_order()
        action = request.POST.get("action")

        if action == "update_status":
            form = OrderStatusForm(request.POST, instance=order)
            if form.is_valid():
                new_status = form.cleaned_data["status"]
                update_order_status(order=order, new_status=new_status, changed_by=request.user)
                if form.cleaned_data.get("notes"):
                    order.notes = form.cleaned_data["notes"]
                    order.save(update_fields=["notes"])
                messages.success(request, f"Order status updated to {order.get_status_display()}.")
            else:
                messages.error(request, "Invalid status update.")

        elif action == "record_payment":
            form = PaymentForm(request.POST)
            if form.is_valid():
                record_payment(
                    order=order,
                    amount=form.cleaned_data["amount"],
                    method=form.cleaned_data["method"],
                    reference=form.cleaned_data.get("reference", ""),
                    recorded_by=request.user,
                )
                messages.success(request, f"Payment of ₦{form.cleaned_data['amount']:,.2f} recorded.")
            else:
                messages.error(request, "Invalid payment details.")

        return redirect("orders:staff_order_detail", order_number=order.order_number)
