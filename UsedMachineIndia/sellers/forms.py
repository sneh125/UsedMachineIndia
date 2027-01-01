import os
import re

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from .models import SellerProfile

User = get_user_model()

GSTIN_REGEX = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$')
ALLOWED_LOGO_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_LOGO_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB


def _apply_bootstrap_classes(fields):
    for field in fields.values():
        widget = field.widget
        existing = widget.attrs.get('class', '')
        widget.attrs['class'] = f'{existing} form-control'.strip()


class SellerUserUpdateForm(forms.ModelForm):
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
        user.role = 'seller'
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class SellerProfileUpdateForm(forms.ModelForm):
    business_name = forms.CharField(max_length=150, required=True)
    business_address = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Factory / Office full address'}),
    )
    city = forms.CharField(max_length=100, required=True)
    state = forms.CharField(max_length=100, required=True)
    gst_number = forms.CharField(max_length=15, required=False)
    business_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe your machinery dealership or manufacturing unit'}),
    )

    class Meta:
        model = SellerProfile
        fields = (
            'business_name',
            'business_address',
            'city',
            'state',
            'gst_number',
            'business_description',
            'business_logo',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_bootstrap_classes(self.fields)
        self.fields['business_name'].widget.attrs['placeholder'] = 'Registered company / workshop name'
        self.fields['city'].widget.attrs['placeholder'] = 'e.g. Ahmedabad'
        self.fields['state'].widget.attrs['placeholder'] = 'e.g. Gujarat'
        self.fields['gst_number'].widget.attrs['placeholder'] = 'e.g. 24ABCDE1234F1Z5 (Optional)'
        self.fields['business_logo'].widget.attrs['accept'] = '.jpg,.jpeg,.png,.webp'

    def clean_gst_number(self):
        gst = self.cleaned_data.get('gst_number', '').strip().upper()
        if gst and not GSTIN_REGEX.match(gst):
            raise ValidationError('Enter a valid 15-character GSTIN (e.g., 24ABCDE1234F1Z5).')
        return gst

    def clean_business_logo(self):
        logo = self.cleaned_data.get('business_logo')
        # Only validate newly uploaded files (InMemoryUploadedFile / TemporaryUploadedFile)
        if logo and hasattr(logo, 'content_type'):
            ext = os.path.splitext(logo.name)[1].lower()
            if ext not in ALLOWED_LOGO_EXTENSIONS:
                raise ValidationError('Unsupported image format. Allowed formats: JPG, JPEG, PNG, WEBP.')
            if logo.size > MAX_LOGO_SIZE_BYTES:
                raise ValidationError('Business logo size must not exceed 2 MB.')
        return logo

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.business_name = self.cleaned_data['business_name'].strip()
        profile.business_address = self.cleaned_data['business_address'].strip()
        profile.city = self.cleaned_data['city'].strip()
        profile.state = self.cleaned_data['state'].strip()
        profile.gst_number = self.cleaned_data.get('gst_number', '')
        profile.business_description = self.cleaned_data.get('business_description', '').strip()
        if commit:
            profile.save()
        return profile
