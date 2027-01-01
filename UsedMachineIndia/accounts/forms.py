import re
from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import (
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError
from django.db import transaction
from sellers.models import SellerProfile

User = get_user_model()


def _apply_bootstrap_classes(fields):
    for field in fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault('class', 'form-check-input')
        else:
            existing = widget.attrs.get('class', '')
            widget.attrs['class'] = f'{existing} form-control'.strip()


class BuyerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            'first_name',
            'last_name',
            'username',
            'email',
            'phone_number',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['first_name'].widget.attrs['placeholder'] = 'First name'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Last name'
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['email'].widget.attrs['placeholder'] = 'name@company.com'
        self.fields['phone_number'].widget.attrs['placeholder'] = '+91 9876543210'
        self.fields['password1'].widget.attrs['placeholder'] = 'Create a strong password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm your password'

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('This username is already taken. Please choose another.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email address already exists.')
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        digits = re.sub(r'[\s\-\(\)]', '', phone)
        if not re.fullmatch(r'\+?\d{10,15}', digits):
            raise ValidationError('Enter a valid phone number (10 to 15 digits).')
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        user.phone_number = self.cleaned_data['phone_number'].strip()
        user.role = 'buyer'
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class SellerRegistrationForm(BuyerRegistrationForm):
    business_name = forms.CharField(max_length=150, required=True)
    business_address = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Factory / Office full address'}),
    )
    city = forms.CharField(max_length=100, required=True)
    state = forms.CharField(max_length=100, required=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['business_name'].widget.attrs['placeholder'] = 'Registered company / workshop name'
        self.fields['city'].widget.attrs['placeholder'] = 'e.g. Ahmedabad'
        self.fields['state'].widget.attrs['placeholder'] = 'e.g. Gujarat'

    def save(self, commit=True):
        with transaction.atomic():
            user = super().save(commit=False)
            user.role = 'seller'
            user.is_staff = False
            user.is_superuser = False
            if commit:
                user.save()
                SellerProfile.objects.create(
                    user=user,
                    business_name=self.cleaned_data['business_name'].strip(),
                    business_address=self.cleaned_data['business_address'].strip(),
                    city=self.cleaned_data['city'].strip(),
                    state=self.cleaned_data['state'].strip(),
                )
        return user


class LoginForm(forms.Form):
    identifier = forms.CharField(
        label='Username or Email',
        max_length=254,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'Enter username or email'}),
    )
    password = forms.CharField(
        label='Password',
        required=True,
        widget=forms.PasswordInput(attrs={'placeholder': 'Enter your password'}),
    )
    remember_me = forms.BooleanField(
        label='Remember Me',
        required=False,
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)

    def clean(self):
        cleaned_data = super().clean()
        identifier = cleaned_data.get('identifier', '').strip()
        password = cleaned_data.get('password')

        if identifier and password:
            username = identifier
            if '@' in identifier:
                matched_user = User.objects.filter(email__iexact=identifier).first()
                if matched_user:
                    username = matched_user.username

            user = authenticate(self.request, username=username, password=password)
            if user is None:
                # Check if user exists but is inactive to provide an accurate message
                candidate = User.objects.filter(username__iexact=username).first()
                if candidate and not candidate.is_active and candidate.check_password(password):
                    raise ValidationError('This account is inactive. Please contact support.')
                raise ValidationError('Invalid username/email or password. Please try again.')

            if not user.is_active:
                raise ValidationError('This account is inactive. Please contact support.')

            self.user_cache = user

        return cleaned_data

    def get_user(self):
        return self.user_cache


class CustomPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['email'].widget.attrs['placeholder'] = 'Enter your registered email address'


class CustomSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['new_password1'].widget.attrs['placeholder'] = 'Enter new password'
        self.fields['new_password2'].widget.attrs['placeholder'] = 'Confirm new password'


class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['old_password'].widget.attrs['placeholder'] = 'Enter current password'
        self.fields['new_password1'].widget.attrs['placeholder'] = 'Enter new password'
        self.fields['new_password2'].widget.attrs['placeholder'] = 'Confirm new password'


class BuyerProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'phone_number')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['username'].disabled = True
        self.fields['username'].help_text = 'Username cannot be changed.'
        self.fields['first_name'].widget.attrs['placeholder'] = 'First name'
        self.fields['last_name'].widget.attrs['placeholder'] = 'Last name'
        self.fields['email'].widget.attrs['placeholder'] = 'name@company.com'
        self.fields['phone_number'].widget.attrs['placeholder'] = '+91 9876543210'

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError('An account with this email address already exists.')
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        digits = re.sub(r'[\s\-\(\)]', '', phone)
        if not re.fullmatch(r'\+?\d{10,15}', digits):
            raise ValidationError('Enter a valid phone number (10 to 15 digits).')
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name'].strip()
        user.last_name = self.cleaned_data['last_name'].strip()
        user.email = self.cleaned_data['email']
        user.phone_number = self.cleaned_data['phone_number'].strip()
        user.role = 'buyer'
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user
