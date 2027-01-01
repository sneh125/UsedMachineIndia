from django.conf import settings
from django.db import models


class SellerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='seller_profile',
    )
    business_name = models.CharField(max_length=150)
    business_address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    gst_number = models.CharField(max_length=15, blank=True)
    business_description = models.TextField(blank=True)
    business_logo = models.ImageField(
        upload_to='sellers/logos/',
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.business_name} ({self.user.username})'
