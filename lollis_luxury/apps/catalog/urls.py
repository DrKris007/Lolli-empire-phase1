from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    # Storefront
    path("", views.StorefrontHomeView.as_view(), name="home"),
    path("shop/", views.ProductListView.as_view(), name="product_list"),
    path("shop/<slug:slug>/", views.CategoryProductListView.as_view(), name="category_detail"),
    path("product/<slug:slug>/", views.ProductDetailView.as_view(), name="product_detail"),
    # Staff — categories
    path("manage/categories/", views.CategoryListView.as_view(), name="staff_category_list"),
    path("manage/categories/add/", views.CategoryCreateView.as_view(), name="staff_category_add"),
    path("manage/categories/<int:pk>/edit/", views.CategoryUpdateView.as_view(), name="staff_category_edit"),
    # Staff — products
    path("manage/products/", views.StaffProductListView.as_view(), name="staff_product_list"),
    path("manage/products/add/", views.ProductCreateView.as_view(), name="staff_product_add"),
    path("manage/products/<int:pk>/edit/", views.ProductUpdateView.as_view(), name="staff_product_edit"),
]
