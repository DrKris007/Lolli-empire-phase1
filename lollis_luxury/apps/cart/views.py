from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.catalog.models import ProductVariant

from .cart import Cart


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/detail.html", {"cart": cart})


@require_POST
def cart_add(request, variant_id):
    cart = Cart(request)
    variant = get_object_or_404(ProductVariant, pk=variant_id, is_active=True)
    try:
        qty = max(1, int(request.POST.get("quantity", 1)))
    except (ValueError, TypeError):
        qty = 1
    override = request.POST.get("override") == "1"

    if variant.stock_quantity < 1:
        messages.error(request, f"Sorry, {variant.product.name} ({variant.display_name}) is out of stock.")
        return redirect("catalog:product_detail", slug=variant.product.slug)

    cart.add(variant, quantity=qty, override_qty=override)
    messages.success(request, f"'{variant.product.name}' added to your cart.")
    return redirect("cart:detail")


@require_POST
def cart_remove(request, variant_id):
    cart = Cart(request)
    cart.remove(variant_id)
    return redirect("cart:detail")


@require_POST
def cart_update(request, variant_id):
    cart = Cart(request)
    variant = get_object_or_404(ProductVariant, pk=variant_id, is_active=True)
    try:
        qty = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        qty = 1
    if qty < 1:
        cart.remove(variant_id)
    else:
        cart.add(variant, quantity=qty, override_qty=True)
    return redirect("cart:detail")
