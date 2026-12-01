# Lolli's Luxury Empire: Phase 1

Django project foundation: architecture, database models, authentication and a
role-protected staff dashboard. The storefront (Phase 2) and checkout (Phase 3)
come next.

## What's in Phase 1

| App | Contains |
|---|---|
| `config/` | Settings split into base / dev / prod, URLs, WSGI/ASGI |
| `apps/core` | Shared base model, role-check mixin, slug helper, home page |
| `apps/accounts` | Custom `User` (roles), login/logout |
| `apps/customers` | `Customer`, `Address` |
| `apps/catalog` | `Category`, `Product`, `ProductVariant`, `ProductImage` |
| `apps/inventory` | `StockMovement` and `services.adjust_stock` (oversell protection) |
| `apps/orders` | `Order`, `OrderItem`, `Payment`, `OrderStatusHistory` |
| `apps/dashboard` | Staff dashboard home at `/manage/` |

## Setup (VS Code)

1. Open this folder in VS Code (File > Open Folder).
2. Open a terminal (Terminal > New Terminal) and create a virtual environment:

   ```bash
   python -m venv venv
   # Windows:        venv\Scripts\activate
   # macOS / Linux:  source venv/bin/activate
   pip install -r requirements/dev.txt
   ```
   Then press `Ctrl+Shift+P` > **Python: Select Interpreter** and pick the `venv` one.

3. Create the PostgreSQL database (in `psql` as the postgres user):

   ```sql
   CREATE USER lolli_user WITH PASSWORD 'change-me';
   CREATE DATABASE lolli_db OWNER lolli_user;
   ALTER USER lolli_user CREATEDB;   -- needed so Django can run tests
   ```

4. Create your settings file:

   ```bash
   cp .env.example .env              # Windows: copy .env.example .env
   python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
   ```
   Paste the printed key into `SECRET_KEY=` in `.env` and make sure `DATABASE_URL` matches step 3.
   (To try the project without PostgreSQL first, use `DATABASE_URL=sqlite:///db.sqlite3`.)

5. Create the tables and the owner account, then start the server:

   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

   **Commit the generated `migrations/` files.** They are part of the project.

## Run the automated tests first

```bash
python manage.py test
```

All tests should pass before you touch anything else. If one fails, send me the full output.

## Manual test checklist

1. Open http://127.0.0.1:8000/ : holding page with a "Staff sign in" button.
2. Open `/manage/` while signed out: you are sent to the login page.
3. Sign in with the superuser: you land on `/manage/` with four stat tiles (all zero).
4. Open `/admin/` > **Categories**, add "Bags". Add a **Product** with a variant (SKU `TOTE-BLK`, low-stock threshold 3).
5. Add stock from the terminal:
   `python manage.py add_stock TOTE-BLK 2`
   Refresh `/manage/`: "Low on stock" is 1 and the variant is listed.
6. Try to remove too much: `python manage.py add_stock TOTE-BLK -5` must fail with "Not enough stock".
7. In `/admin/` > **Stock movements**: the +2 entry is there and cannot be edited.
8. In `/admin/` > **Users**, add a user with role *Customer*, sign in as them and open `/manage/`: you must get **403 Forbidden**.
9. Add a user with role *Sales staff* and sign in: `/manage/` must work.
10. Click **Sign out**: you are returned to the login page.

## Rules to keep

- **Never edit `stock_quantity` by hand.** Always use `apps.inventory.services.adjust_stock`. The admin screen makes the field read-only for this reason.
- Money is `DecimalField`, never float.
- `.env` holds secrets and is never committed.

## Known gaps (planned)

- Phase 2: storefront, product screens for staff
- Phase 3: cart, checkout, order workflow, totals and payment-status logic
- Phase 4: staff stock screens (replaces the `add_stock` command)
- Phase 6: per-role permissions on every screen (only the dashboard is guarded now)
- Phase 7: change the `/admin/` URL, finish production security settings, add HTTPS-related config, pin dependencies, add a backup plan
- Phone numbers are stored as typed; normalisation (e.g. 0801... vs +234801...) comes with customer management in Phase 5
- Bootstrap, Font Awesome and Google Fonts load from CDNs, so the pages need internet access
