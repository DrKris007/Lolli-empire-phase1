from django.conf import settings


def business(request):
    """
    Inject business-wide settings and storefront nav categories into every template.
    """
    from apps.catalog.models import Category

    return {
        "BUSINESS_NAME": settings.BUSINESS_NAME,
        "WHATSAPP_NUMBER": settings.WHATSAPP_NUMBER,
        "CURRENCY_SYMBOL": settings.CURRENCY_SYMBOL,
        "nav_categories": Category.objects.filter(is_active=True, parent=None)[:8],
    }
