from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


def _generate_unique_slug(model_cls, value, instance_pk=None):
    base_slug = slugify(value) or 'item'
    slug = base_slug
    counter = 1
    qs = model_cls.objects.all()
    if instance_pk:
        qs = qs.exclude(pk=instance_pk)
    while qs.filter(slug=slug).exists():
        slug = f'{base_slug}-{counter}'
        counter += 1
    return slug


class MachineryCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to='machinery/categories/',
        blank=True,
        null=True,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Machinery Category'
        verbose_name_plural = 'Machinery Categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _generate_unique_slug(MachineryCategory, self.name, self.pk)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Machinery(models.Model):
    CONDITION_CHOICES = [
        ('new', 'New'),
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('fair', 'Fair'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('sold', 'Sold'),
    ]

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='machinery_listings',
    )
    category = models.ForeignKey(
        MachineryCategory,
        on_delete=models.PROTECT,
        related_name='machines',
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=230, unique=True, blank=True)
    description = models.TextField()
    brand = models.CharField(max_length=120)
    model_number = models.CharField(max_length=120, blank=True)
    manufacturing_year = models.PositiveIntegerField(
        validators=[MinValueValidator(1950), MaxValueValidator(2035)],
    )
    condition = models.CharField(
        max_length=20,
        choices=CONDITION_CHOICES,
        default='good',
    )
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('1.00'))],
    )
    negotiable = models.BooleanField(default=False)
    location = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    specifications = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
    )
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Machinery'
        verbose_name_plural = 'Machinery'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _generate_unique_slug(Machinery, self.title, self.pk)
        super().save(*args, **kwargs)

    @property
    def primary_image(self):
        return self.images.first()

    def __str__(self):
        return f'{self.title} ({self.brand})'


class MachineryImage(models.Model):
    machinery = models.ForeignKey(
        Machinery,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='machinery/images/')
    alt_text = models.CharField(max_length=200, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['uploaded_at', 'id']

    def __str__(self):
        return f'Image for {self.machinery.title}'
