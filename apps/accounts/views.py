from django.contrib.auth.views import LoginView
from django.urls import reverse


class StaffLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        explicit = self.get_redirect_url()
        if explicit:
            return explicit
        if self.request.user.is_staff_member:
            return reverse("dashboard:home")
        return reverse("core:home")
