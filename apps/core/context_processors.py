from django.conf import settings


def business(request):
    return {
        "BUSINESS_NAME": settings.BUSINESS_NAME,
        "WHATSAPP_NUMBER": settings.WHATSAPP_NUMBER,
        "CURRENCY_SYMBOL": settings.CURRENCY_SYMBOL,
    }
