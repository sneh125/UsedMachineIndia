import os

from django import forms
from django.core.exceptions import ValidationError

from machinery.forms import MachineryForm
from machinery.models import Machinery, MachineryCategory

ALLOWED_CATEGORY_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_CATEGORY_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB


class CategoryForm(forms.ModelForm):
    class Meta:
        model = MachineryCategory
        fields = ('name', 'description', 'image', 'is_active')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'form-check-input'
            else:
                widget.attrs['class'] = 'form-control'
        self.fields['name'].widget.attrs['placeholder'] = 'e.g. CNC Machines'
        self.fields['description'].widget.attrs['placeholder'] = 'Short category description...'
        self.fields['image'].widget.attrs['accept'] = '.jpg,.jpeg,.png,.webp'

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        qs = MachineryCategory.objects.filter(name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('A machinery category with this name already exists.')
        return name

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image and hasattr(image, 'content_type'):
            ext = os.path.splitext(image.name)[1].lower()
            if ext not in ALLOWED_CATEGORY_IMAGE_EXTENSIONS:
                raise ValidationError('Unsupported image format. Allowed: JPG, JPEG, PNG, WEBP.')
            if image.size > MAX_CATEGORY_IMAGE_BYTES:
                raise ValidationError('Category image size must not exceed 2 MB.')
        return image


class AdminMachineryEditForm(MachineryForm):
    class Meta(MachineryForm.Meta):
        model = Machinery
        fields = MachineryForm.Meta.fields + ('status', 'rejection_reason')
        widgets = {
            **MachineryForm.Meta.widgets,
            'rejection_reason': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = MachineryCategory.objects.all()
        self.fields['status'].widget.attrs['class'] = 'form-select'
        self.fields['rejection_reason'].widget.attrs['class'] = 'form-control'
        self.fields['rejection_reason'].widget.attrs['placeholder'] = 'Optional reason if listing is rejected'

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('status') == 'approved':
            cleaned_data['rejection_reason'] = ''
        return cleaned_data
