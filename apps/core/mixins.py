from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Restrict a class-based view to users holding one of `allowed_roles`.

    Anonymous users are redirected to the login page; logged-in users
    without a permitted role receive a 403 response.
    """

    allowed_roles = ()

    def test_func(self):
        user = self.request.user
        return user.is_active and user.has_role(*self.allowed_roles)
