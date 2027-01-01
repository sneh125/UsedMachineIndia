import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Enquiry


class EnquiryCreateForm(forms.ModelForm):
    class Meta:
        model = Enquiry
        fields = ('subject', 'message', 'phone')
        widgets = {
            'subject': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'e.g. Price & inspection enquiry for this machine',
                }
            ),
            'message': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'placeholder': 'Share your requirement, expected timeline, or inspection request...',
                }
            ),
            'phone': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': '+91 9876543210',
                }
            ),
        }

    def clean_subject(self):
        subject = self.cleaned_data.get('subject', '').strip()
        if len(subject) < 3:
            raise ValidationError('Subject must be at least 3 characters long.')
        return subject

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise ValidationError('Please provide a detailed message (at least 10 characters).')
        return message

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        digits = re.sub(r'[\s\-\(\)]', '', phone)
        if not re.fullmatch(r'\+?\d{10,15}', digits):
            raise ValidationError('Enter a valid phone number (10 to 15 digits).')
        return phone


class SellerEnquiryResponseForm(forms.ModelForm):
    RESPONSE_STATUS_CHOICES = [
        ('responded', 'Responded'),
        ('closed', 'Closed'),
    ]

    status = forms.ChoiceField(
        choices=RESPONSE_STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = Enquiry
        fields = ('seller_response', 'status')
        widgets = {
            'seller_response': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'placeholder': 'Write your response, availability, inspection schedule, or quotation details...',
                }
            ),
        }

    def clean_seller_response(self):
        return self.cleaned_data.get('seller_response', '').strip()

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        response_text = cleaned_data.get('seller_response', '')
        if status == 'responded' and not response_text:
            self.add_error('seller_response', 'Please enter a response when marking as Responded.')
        return cleaned_data
