import os
from datetime import date

from django import forms
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from .models import Machinery, MachineryCategory

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_IMAGES_PER_LISTING = 10


def validate_machinery_image(uploaded_file):
    """Validate uploaded machinery image extension, size, and image integrity."""
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f'"{uploaded_file.name}" has an unsupported format. Allowed: JPG, JPEG, PNG, WEBP.'
        )
    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError(
            f'"{uploaded_file.name}" exceeds the 5 MB file size limit.'
        )
    try:
        img = Image.open(uploaded_file)
        img.verify()
    except (UnidentifiedImageError, OSError):
        raise ValidationError(
            f'"{uploaded_file.name}" is not a valid or readable image file.'
        )
    finally:
        uploaded_file.seek(0)


class MachineryForm(forms.ModelForm):
    class Meta:
        model = Machinery
        fields = (
            'title',
            'category',
            'description',
            'brand',
            'model_number',
            'manufacturing_year',
            'condition',
            'price',
            'negotiable',
            'location',
            'city',
            'state',
            'specifications',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'specifications': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = MachineryCategory.objects.filter(is_active=True)
        self.fields['category'].empty_label = 'Select machinery category'

        placeholders = {
            'title': 'e.g. LMW Smarturn CNC Lathe',
            'brand': 'e.g. LMW / Haas / Atlas Copco',
            'model_number': 'e.g. LL20T-L5 (Optional)',
            'manufacturing_year': 'e.g. 2019',
            'price': 'e.g. 1250000',
            'location': 'e.g. Plot 42, GIDC Vatva, Phase II',
            'city': 'e.g. Ahmedabad',
            'state': 'e.g. Gujarat',
            'description': 'Describe overall working condition, usage hours, maintenance history...',
            'specifications': 'Power rating, chuck size, tonnage, dimensions, controller...',
        }

        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'form-check-input'
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = 'form-select'
            else:
                widget.attrs['class'] = 'form-control'
            if name in placeholders:
                widget.attrs['placeholder'] = placeholders[name]

    def clean_manufacturing_year(self):
        year = self.cleaned_data.get('manufacturing_year')
        max_year = date.today().year + 1
        if year is not None and (year < 1950 or year > max_year):
            raise ValidationError(f'Manufacturing year must be between 1950 and {max_year}.')
        return year

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price <= 0:
            raise ValidationError('Price must be greater than zero.')
        return price
