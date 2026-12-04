# Lolli's Luxury Empire — Phase 2

Built on top of Phase 1. This phase adds the customer-facing storefront and
the staff product and category management screens.

## What's new in Phase 2

| Area | What was added |
|---|---|
| Storefront | Homepage with hero, featured products, category tiles |
| Storefront | Product listing page with search, category, price and colour filters |
| Storefront | Product detail page: image gallery, variant picker, WhatsApp order button |
| Staff | Product list (search + status filter), add product, edit product |
| Staff | Category list, add category, edit category |
| Staff dashboard | Navigation bar now links to Products and Categories |
| Design | Full luxury theme: hero section, product cards, gallery, variant buttons |

## Applying Phase 2 to your existing project

If you are pulling this into the Phase 1 project already on your machine, the
changed and new files are:

**Modified**
- `config/urls.py` — root URL now points to catalog
- `apps/core/context_processors.py` — now also injects `nav_categories`
- `apps/core/urls.py` — emptied (catalog handles `/`)
- `apps/core/views.py` — emptied (StorefrontHomeView moved to catalog)
- `apps/dashboard/views.py` — no logic change, only kept in sync
- `apps/dashboard/urls.py` — no change
- `apps/catalog/tests.py` — replaced with full Phase 2 test suite
- `static/css/theme.css` — extended with storefront styles
- `templates/dashboard/base_dashboard.html` — nav now has Products and Categories links

**New**
- `apps/catalog/forms.py`
- `apps/catalog/views.py`
- `apps/catalog/urls.py`
- `templates/storefront/base_storefront.html`
- `templates/storefront/home.html`
- `templates/storefront/_product_card.html`
- `templates/storefront/product_list.html`
- `templates/storefront/product_detail.html`
- `templates/dashboard/products/list.html`
- `templates/dashboard/products/form.html`
- `templates/dashboard/categories/list.html`
- `templates/dashboard/categories/form.html`

## Setup (from Phase 1)

No new pip packages or database migrations are needed for Phase 2.

```
python manage.py test
python manage.py runserver
```

## Manual test checklist

1. Open http://127.0.0.1:8000/ — the luxury hero section should load.
2. If you have no products yet, add a category and product via the staff screens (step 4).
3. Click **Shop the collection** — product list loads, all active products shown.
4. Sign in as an Inventory or Manager staff member, go to `/manage/`.
   - Click **Categories** → **Add category** → add "Bags" and "Slippers".
   - Click **Products** → **Add product** → fill in name, category, base price, at least one variant (SKU required), and optionally an image. Save.
5. Back on the storefront, the product should appear in the shop listing.
6. Click the product card — detail page loads with WhatsApp order button (if `WHATSAPP_NUMBER` is set in `.env`).
7. If the product has multiple colours or sizes, clicking each variant button should update the WhatsApp message text.
8. Try adding a product without a SKU — the form should reject it and stay on the page.
9. Set a product to Inactive (edit → uncheck Active). It should disappear from the storefront but still appear in the staff product list.
10. As a Customer-role user, try to open `/manage/products/` — you should get a 403.

## Known gaps (coming phases)

- Cart and checkout: the "Add to cart" button is on the detail page but disabled. Phase 3 activates it.
- Product images: uploaded to `media/` locally. Cloud storage is handled in Phase 7.
- Pagination on the storefront product list uses a full query string rebuild which can include stale params; this is cleaned up in Phase 5.
- No delete for products or categories (activate/deactivate is deliberate to keep order history intact). A hard-delete option for owners can be added in Phase 6.
