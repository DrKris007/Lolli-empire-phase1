from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Min, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import DetailView, ListView, TemplateView
from django.views.generic.edit import CreateView, UpdateView

from apps.accounts.models import User
from apps.core.mixins import RoleRequiredMixin

from .forms import (
    CategoryForm,
    ProductForm,
    ProductImageFormSet,
    ProductSearchForm,
    ProductVariantFormSet,
)
from .models import Category, Product, ProductImage, ProductVariant

STAFF_PRODUCT_ROLES = (User.Role.OWNER, User.Role.MANAGER, User.Role.INVENTORY)


# ── Storefront ────────────────────────────────────────────────────────────────

class StorefrontHomeView(TemplateView):
    template_name = "storefront/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["featured_products"] = (
            Product.objects.filter(is_active=True, is_featured=True)
            .prefetch_related(
                Prefetch("images", queryset=ProductImage.objects.filter(is_primary=True), to_attr="primary_images"),
                "variants",
            )[:8]
        )
        context["categories"] = Category.objects.filter(is_active=True, parent=None)
        return context


class ProductListView(ListView):
    template_name = "storefront/product_list.html"
    context_object_name = "products"
    paginate_by = 12

    def get_queryset(self):
        qs = (
            Product.objects.filter(is_active=True)
            .prefetch_related(
                Prefetch("images", queryset=ProductImage.objects.filter(is_primary=True), to_attr="primary_images"),
                "variants",
            )
            .annotate(min_price=Min("variants__price_override"))
        )
        form = ProductSearchForm(self.request.GET)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            category = form.cleaned_data.get("category")
            min_price = form.cleaned_data.get("min_price")
            max_price = form.cleaned_data.get("max_price")
            color = form.cleaned_data.get("color")
            if q:
                qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(variants__sku__icontains=q)).distinct()
            if category:
                qs = qs.filter(Q(category=category) | Q(category__parent=category))
            if min_price is not None:
                qs = qs.filter(base_price__gte=min_price)
            if max_price is not None:
                qs = qs.filter(base_price__lte=max_price)
            if color:
                qs = qs.filter(variants__color__icontains=color).distinct()
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_form"] = ProductSearchForm(self.request.GET)
        context["categories"] = Category.objects.filter(is_active=True, parent=None)
        return context


class CategoryProductListView(ProductListView):
    template_name = "storefront/product_list.html"

    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs["slug"], is_active=True)
        qs = super().get_queryset()
        return qs.filter(Q(category=self.category) | Q(category__parent=self.category))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["current_category"] = self.category
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = "storefront/product_detail.html"
    context_object_name = "product"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Product.objects.filter(is_active=True).prefetch_related("images", "variants")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object
        variants = product.variants.filter(is_active=True)
        context["variants"] = variants
        context["colors"] = sorted({v.color for v in variants if v.color})
        context["sizes"] = sorted({v.size for v in variants if v.size})
        context["primary_image"] = product.images.filter(is_primary=True).first() or product.images.first()
        return context


# ── Staff: categories ─────────────────────────────────────────────────────────

class CategoryListView(RoleRequiredMixin, ListView):
    model = Category
    template_name = "dashboard/categories/list.html"
    context_object_name = "categories"
    allowed_roles = STAFF_PRODUCT_ROLES

    def get_queryset(self):
        return Category.objects.select_related("parent").order_by("name")


class CategoryCreateView(RoleRequiredMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "dashboard/categories/form.html"
    allowed_roles = STAFF_PRODUCT_ROLES

    def get_success_url(self):
        from django.urls import reverse
        return reverse("catalog:staff_category_list")

    def form_valid(self, form):
        messages.success(self.request, f"Category '{form.instance.name}' created.")
        return super().form_valid(form)


class CategoryUpdateView(RoleRequiredMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "dashboard/categories/form.html"
    allowed_roles = STAFF_PRODUCT_ROLES

    def get_success_url(self):
        from django.urls import reverse
        return reverse("catalog:staff_category_list")

    def form_valid(self, form):
        messages.success(self.request, f"Category '{form.instance.name}' updated.")
        return super().form_valid(form)


# ── Staff: products ───────────────────────────────────────────────────────────

class StaffProductListView(RoleRequiredMixin, ListView):
    template_name = "dashboard/products/list.html"
    context_object_name = "products"
    paginate_by = 20
    allowed_roles = STAFF_PRODUCT_ROLES

    def get_queryset(self):
        qs = Product.objects.select_related("category").prefetch_related("variants")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(variants__sku__icontains=q)).distinct()
        status = self.request.GET.get("status", "")
        if status == "active":
            qs = qs.filter(is_active=True)
        elif status == "inactive":
            qs = qs.filter(is_active=False)
        return qs.order_by("-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = self.request.GET.get("q", "")
        context["status"] = self.request.GET.get("status", "")
        return context


class ProductCreateView(RoleRequiredMixin, TemplateView):
    template_name = "dashboard/products/form.html"
    allowed_roles = STAFF_PRODUCT_ROLES

    def get_forms(self, data=None, files=None):
        return {
            "form": ProductForm(data),
            "variant_formset": ProductVariantFormSet(data, prefix="variants"),
            "image_formset": ProductImageFormSet(data, files, prefix="images"),
        }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.get_forms())
        context["action"] = "Add product"
        return context

    def post(self, request, *args, **kwargs):
        forms = self.get_forms(request.POST, request.FILES)
        form = forms["form"]
        variant_formset = forms["variant_formset"]
        image_formset = forms["image_formset"]
        if form.is_valid() and variant_formset.is_valid() and image_formset.is_valid():
            with transaction.atomic():
                product = form.save()
                variants = variant_formset.save(commit=False)
                for v in variants:
                    v.product = product
                    v.save()
                for v in variant_formset.deleted_objects:
                    v.delete()
                images = image_formset.save(commit=False)
                for img in images:
                    img.product = product
                    img.save()
                for img in image_formset.deleted_objects:
                    img.delete()
            messages.success(request, f"'{product.name}' added.")
            from django.urls import reverse
            return redirect(reverse("catalog:staff_product_list"))
        context = self.get_context_data(**kwargs)
        context.update(forms)
        return self.render_to_response(context)


class ProductUpdateView(RoleRequiredMixin, TemplateView):
    template_name = "dashboard/products/form.html"
    allowed_roles = STAFF_PRODUCT_ROLES

    def get_product(self):
        return get_object_or_404(Product, pk=self.kwargs["pk"])

    def get_forms(self, product, data=None, files=None):
        return {
            "form": ProductForm(data, instance=product),
            "variant_formset": ProductVariantFormSet(data, instance=product, prefix="variants"),
            "image_formset": ProductImageFormSet(data, files, instance=product, prefix="images"),
        }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.get_product()
        context.update(self.get_forms(product))
        context["product"] = product
        context["action"] = f"Edit — {product.name}"
        return context

    def post(self, request, *args, **kwargs):
        product = self.get_product()
        forms = self.get_forms(product, request.POST, request.FILES)
        form = forms["form"]
        variant_formset = forms["variant_formset"]
        image_formset = forms["image_formset"]
        if form.is_valid() and variant_formset.is_valid() and image_formset.is_valid():
            with transaction.atomic():
                product = form.save()
                variants = variant_formset.save(commit=False)
                for v in variants:
                    v.product = product
                    v.save()
                for v in variant_formset.deleted_objects:
                    v.delete()
                images = image_formset.save(commit=False)
                for img in images:
                    img.product = product
                    img.save()
                for img in image_formset.deleted_objects:
                    img.delete()
            messages.success(request, f"'{product.name}' updated.")
            from django.urls import reverse
            return redirect(reverse("catalog:staff_product_list"))
        context = self.get_context_data(**kwargs)
        context.update(forms)
        return self.render_to_response(context)
