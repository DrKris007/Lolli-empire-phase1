# Lolli's Luxury Empire — Phase 3

Cart, checkout, order management and customer accounts.

## What's new

| Area | What was added |
|---|---|
| Cart | Session-based cart (guests + logged-in), add/remove/update qty, stock cap |
| Checkout | Delivery details form, order placed atomically, stock deducted at order time |
| Confirmation | Order number, item summary, WhatsApp follow-up button |
| Customer accounts | Register, sign in, My Orders list, order detail |
| Staff: Orders | Order list with filters, order detail, update status, record payments |
| Dashboard nav | Orders link added |
| Storefront nav | Cart icon with item count, Register / Sign in / My Orders links |
| Product detail | "Add to cart" button now live; variant selection updates the cart action URL |

## Applying to your existing project

**New files**
- `apps/cart/` (entire app — add to `INSTALLED_APPS` and `CONTEXT_PROCESSORS`)
- `apps/orders/services.py`, `apps/orders/forms.py`, `apps/orders/views.py`, `apps/orders/urls.py`
- `apps/accounts/forms.py`
- `templates/cart/detail.html`
- `templates/orders/checkout.html`, `confirmation.html`, `my_orders.html`, `my_order_detail.html`
- `templates/accounts/register.html`
- `templates/dashboard/orders/list.html`, `detail.html`

**Modified**
- `config/urls.py` — adds cart and orders URL includes
- `config/settings/base.py` — adds `apps.cart` and cart context processor
- `apps/accounts/views.py` and `urls.py` — adds register view
- `apps/orders/tests.py` — full Phase 3 test suite
- `templates/storefront/base_storefront.html` — cart icon + account links in nav
- `templates/storefront/product_detail.html` — Add to Cart button active
- `templates/dashboard/base_dashboard.html` — Orders link in nav
- `static/css/theme.css` — cart and order status badge styles

**No new migrations.** Cart is session-only. Orders models were already defined in Phase 1.

## Setup

```
python manage.py test
python manage.py runserver
```

## Manual test checklist

1. Browse to the shop, open a product detail page. The Add to Cart button is now active.
2. Add a product (try different variants if set up). The cart icon in the nav shows a count badge.
3. Open the cart — items listed with correct prices and line totals. Update qty and remove work.
4. Click "Proceed to checkout". Fill in delivery details and place the order.
5. The confirmation page shows the order number and items. The WhatsApp button opens a pre-filled chat (if `WHATSAPP_NUMBER` is set).
6. Try placing an order with more quantity than stock — the checkout must refuse with an error message and no order is saved.
7. Register a new customer account. After registration you are signed in and landed on "My orders".
8. Place another order while signed in. It appears in My Orders.
9. Sign in as a Sales staff user. Open `/manage/orders/` — the order appears.
10. Open the order. Update status to Confirmed. Check the history panel shows the change.
11. Record a partial payment (e.g. ₦5,000 cash). Payment status changes to "Part-paid". Record the remainder — status changes to "Paid".
12. Confirm Inventory staff get 403 on `/manage/orders/`.
13. As a Customer-role user, try to open `/manage/orders/` — 403.

## Rules to keep

- **Stock is deducted at order placement**, not at "add to cart". The cart is advisory; oversell is blocked in `create_order_from_cart` with `select_for_update`.
- Prices and product names are **snapshotted** in `OrderItem`. Changing a product's price later never rewrites old orders.
- Payment collection is **manual** (cash, bank transfer, pay-on-delivery). A gateway like Paystack slots into `record_payment` in a later phase.

## Known gaps (coming phases)

- Phase 4: staff stock-movement screens (replace the terminal command)
- Phase 5: sales reports, customer management screen
- Phase 6: full role enforcement across every screen, staff management
- Phase 7: security hardening and deployment
