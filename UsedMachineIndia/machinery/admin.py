from django.contrib import admin

from .models import Machinery, MachineryCategory, MachineryImage


class MachineryImageInline(admin.TabularInline):
    model = MachineryImage
    extra = 1


@admin.register(MachineryCategory)
class MachineryCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Machinery)
class MachineryAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'seller', 'brand', 'price', 'city', 'status', 'created_at')
    list_filter = ('status', 'condition', 'category', 'state')
    search_fields = ('title', 'brand', 'model_number', 'city', 'seller__username')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [MachineryImageInline]


@admin.register(MachineryImage)
class MachineryImageAdmin(admin.ModelAdmin):
    list_display = ('machinery', 'alt_text', 'uploaded_at')
    search_fields = ('machinery__title', 'alt_text')
