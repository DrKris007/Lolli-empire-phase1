from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    # Customer
    path("checkout/", views.checkout, name="checkout"),
    path("confirmation/<str:order_number>/", views.order_confirmation, name="confirmation"),
    path("my-orders/", views.my_orders, name="my_orders"),
    path("my-orders/<str:order_number>/", views.my_order_detail, name="my_order_detail"),
    # Staff
    path("manage/orders/", views.StaffOrderListView.as_view(), name="staff_order_list"),
    path("manage/orders/<str:order_number>/", views.StaffOrderDetailView.as_view(), name="staff_order_detail"),
]
