from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from apps.customers.models import Customer

User = get_user_model()


class CustomerRegistrationForm(UserCreationForm):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}),
    )
    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone number"}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Email (optional)"}),
    )

    class Meta:
        model = User
        fields = ("username", "full_name", "phone", "email", "password1", "password2")
        widgets = {"username": forms.TextInput(attrs={"class": "form-control"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in ("password1", "password2"):
            self.fields[field].widget.attrs["class"] = "form-control"

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if Customer.objects.filter(phone=phone).exists():
            raise forms.ValidationError("An account with this phone number already exists.")
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CUSTOMER
        full_name = self.cleaned_data["full_name"]
        parts = full_name.split(None, 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.phone = self.cleaned_data["phone"]
        user.email = self.cleaned_data.get("email", "")
        if commit:
            user.save()
            Customer.objects.create(
                user=user,
                full_name=full_name,
                phone=self.cleaned_data["phone"],
                email=self.cleaned_data.get("email", ""),
            )
        return user
