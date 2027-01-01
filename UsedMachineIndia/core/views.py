from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import redirect, render

from machinery.models import Machinery, MachineryCategory

from .models import ContactMessage

INDIAN_INDUSTRIAL_CITIES = [
    'Ahmedabad',
    'Pune',
    'Rajkot',
    'Surat',
    'Coimbatore',
    'Chennai',
    'Bengaluru',
    'Faridabad',
    'Ludhiana',
    'Vadodara',
]


def home(request):
    featured_machines = (
        Machinery.objects.filter(status='approved', category__is_active=True)
        .select_related('category', 'seller', 'seller__seller_profile')
        .prefetch_related('images')[:6]
    )
    active_categories = MachineryCategory.objects.filter(is_active=True).annotate(
        approved_count=Count('machines', filter=Q(machines__status='approved'))
    )[:8]

    return render(
        request,
        'core/home.html',
        {
            'featured_machines': featured_machines,
            'active_categories': active_categories,
            'cities': INDIAN_INDUSTRIAL_CITIES,
        },
    )


def about(request):
    return render(request, 'core/about.html')


def how_it_works(request):
    return render(request, 'core/how_it_works.html')


def seller_info(request):
    return render(request, 'core/seller_info.html')


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        subject = request.POST.get('subject', 'general').strip() or 'general'
        message_text = request.POST.get('message', '').strip()

        if name and email and message_text:
            ContactMessage.objects.create(
                name=name,
                email=email,
                phone=phone,
                subject=subject,
                message=message_text,
            )
            messages.success(
                request,
                f'Thank you, {name}! Your message has been received. Expect a response within 4 business hours.'
            )
            return redirect('contact')

        messages.error(request, 'Please fill in your name, email address, and message.')

    return render(request, 'core/contact.html')
