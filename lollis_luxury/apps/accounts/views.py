from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import CustomerRegistrationForm


class StaffLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        explicit = self.get_redirect_url()
        if explicit:
            return explicit
        if self.request.user.is_staff_member:
            return reverse("dashboard:home")
        return reverse("catalog:home")


def register(request):
    if request.user.is_authenticated:
        return redirect("catalog:home")
    if request.method == "POST":
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created! You're now signed in.")
            return redirect("orders:my_orders")
    else:
        form = CustomerRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})
