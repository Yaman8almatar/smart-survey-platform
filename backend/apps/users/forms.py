from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from core.enums import Gender, Governorate, Interest


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxSelectMultiple):
                css_class = "form-check-input"
            elif isinstance(field.widget, forms.Select):
                css_class = "form-select"
            else:
                css_class = "form-control"
            field.widget.attrs["class"] = css_class


class ServiceProviderRegistrationForm(BootstrapFormMixin, forms.Form):
    name = forms.CharField(max_length=255)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput, strip=False)
    confirm_password = forms.CharField(widget=forms.PasswordInput, strip=False)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password:
            if password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
            else:
                try:
                    validate_password(password)
                except DjangoValidationError as err:
                    self.add_error("password", err)

        return cleaned_data


class RespondentRegistrationForm(BootstrapFormMixin, forms.Form):
    name = forms.CharField(max_length=255)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput, strip=False)
    confirm_password = forms.CharField(widget=forms.PasswordInput, strip=False)
    age = forms.IntegerField(min_value=1, max_value=120, widget=forms.TextInput(attrs={"inputmode": "numeric", "pattern": "[0-9]*"}))
    gender = forms.ChoiceField(
        choices=[
            (Gender.MALE, Gender.MALE.label),
            (Gender.FEMALE, Gender.FEMALE.label),
        ]
    )
    region = forms.ChoiceField(
        choices=[("", "Choose your governorate"), *Governorate.choices]
    )
    interests = forms.MultipleChoiceField(
        choices=Interest.choices,
        widget=forms.CheckboxSelectMultiple,
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password:
            if password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
            else:
                try:
                    validate_password(password)
                except DjangoValidationError as err:
                    self.add_error("password", err)

        return cleaned_data


class LoginForm(BootstrapFormMixin, forms.Form):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput, strip=False)


class EmailRequestForm(BootstrapFormMixin, forms.Form):
    """One email field: the resend-confirmation and password-reset request pages."""

    email = forms.EmailField()


class NewPasswordForm(BootstrapFormMixin, forms.Form):
    """New password twice; AccountEmailService checks they match and pass the validators."""

    new_password1 = forms.CharField(widget=forms.PasswordInput, strip=False)
    new_password2 = forms.CharField(widget=forms.PasswordInput, strip=False)
