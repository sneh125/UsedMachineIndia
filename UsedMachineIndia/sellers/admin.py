from django.contrib import admin
from .models import SellerProfile


@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'user', 'city', 'state', 'gst_number', 'created_at')
    search_fields = ('business_name', 'user__username', 'city', 'state', 'gst_number')
