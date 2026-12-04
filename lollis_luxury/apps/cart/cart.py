"""
Session-based shopping cart.
Works for guests and logged-in customers — no database writes until checkout.
Cart data lives in request.session["cart"] as:
  { "<variant_id>": {"qty": int, "price": str, "name": str, "variant": str, "sku": str} }
"""
from decimal import Decimal

from apps.catalog.models import ProductVariant

CART_SESSION_KEY = "cart"


class Cart:
    def __init__(self, request):
        self.session = request.session
        self._cart = self.session.setdefault(CART_SESSION_KEY, {})

    def _save(self):
        self.session.modified = True

    def add(self, variant, quantity=1, override_qty=False):
        key = str(variant.pk)
        if key not in self._cart:
            self._cart[key] = {
                "qty": 0,
                "price": str(variant.price),
                "name": variant.product.name,
                "variant": variant.display_name,
                "sku": variant.sku,
                "slug": variant.product.slug,
            }
        if override_qty:
            self._cart[key]["qty"] = quantity
        else:
            self._cart[key]["qty"] += quantity
        # Cap at available stock
        self._cart[key]["qty"] = min(self._cart[key]["qty"], variant.stock_quantity)
        self._save()

    def remove(self, variant_id):
        key = str(variant_id)
        if key in self._cart:
            del self._cart[key]
            self._save()

    def clear(self):
        self.session.pop(CART_SESSION_KEY, None)
        self.session.modified = True

    def __iter__(self):
        variant_ids = list(self._cart.keys())
        variants = {
            str(v.pk): v
            for v in ProductVariant.objects.filter(pk__in=variant_ids).select_related("product")
        }
        for key, item in self._cart.items():
            variant = variants.get(key)
            if variant is None:
                continue
            yield {
                "variant_id": int(key),
                "variant": variant,
                "qty": item["qty"],
                "price": Decimal(item["price"]),
                "line_total": Decimal(item["price"]) * item["qty"],
                "name": item["name"],
                "variant_label": item["variant"],
                "sku": item["sku"],
                "slug": item.get("slug", ""),
            }

    def __len__(self):
        return sum(item["qty"] for item in self._cart.values())

    @property
    def subtotal(self):
        return sum(Decimal(item["price"]) * item["qty"] for item in self._cart.values())

    @property
    def is_empty(self):
        return not bool(self._cart)
