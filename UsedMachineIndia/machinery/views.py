from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from .models import Machinery, MachineryCategory

SORT_OPTIONS = {
    'latest': '-created_at',
    'oldest': 'created_at',
    'price_low': 'price',
    'price_high': '-price',
}
MACHINERY_PER_PAGE = 9


def _parse_non_negative_decimal(raw_value, field_label, errors):
    if not raw_value:
        return None
    try:
        parsed = Decimal(raw_value)
    except (InvalidOperation, ValueError):
        errors.append(f'{field_label} must be a valid number.')
        return None
    if parsed < 0:
        errors.append(f'{field_label} cannot be negative.')
        return None
    return parsed


def _filter_and_paginate_machinery(request, active_category=None):
    machines = (
        Machinery.objects.filter(status='approved', category__is_active=True)
        .select_related('category', 'seller')
        .prefetch_related('images')
    )

    q = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    city = request.GET.get('city', '').strip()
    state = request.GET.get('state', '').strip()
    min_price_raw = request.GET.get('min_price', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()
    condition_raw = request.GET.get('condition', '').strip()
    sort_key = request.GET.get('sort', 'latest').strip()

    filter_errors = []
    active_filters = []

    if q:
        machines = machines.filter(
            Q(title__icontains=q)
            | Q(brand__icontains=q)
            | Q(model_number__icontains=q)
            | Q(description__icontains=q)
            | Q(city__icontains=q)
            | Q(state__icontains=q)
        )
        active_filters.append(('Search', q))

    selected_category = active_category
    if selected_category is not None:
        machines = machines.filter(category=selected_category)
        active_filters.append(('Category', selected_category.name))
    elif category_slug:
        matched_category = MachineryCategory.objects.filter(
            slug=category_slug,
            is_active=True,
        ).first()
        if matched_category:
            selected_category = matched_category
            machines = machines.filter(category=matched_category)
            active_filters.append(('Category', matched_category.name))
        else:
            machines = machines.none()
            filter_errors.append('Selected category was not found.')

    if city:
        machines = machines.filter(city__icontains=city)
        active_filters.append(('City', city))

    if state:
        machines = machines.filter(state__icontains=state)
        active_filters.append(('State', state))

    min_price = _parse_non_negative_decimal(min_price_raw, 'Minimum price', filter_errors)
    max_price = _parse_non_negative_decimal(max_price_raw, 'Maximum price', filter_errors)

    if min_price is not None and max_price is not None and min_price > max_price:
        filter_errors.append('Minimum price cannot be greater than maximum price.')
    else:
        if min_price is not None:
            machines = machines.filter(price__gte=min_price)
            active_filters.append(('Min Price', f'₹ {min_price_raw}'))
        if max_price is not None:
            machines = machines.filter(price__lte=max_price)
            active_filters.append(('Max Price', f'₹ {max_price_raw}'))

    valid_conditions = dict(Machinery.CONDITION_CHOICES)
    condition_val = condition_raw.lower()
    if condition_raw:
        if condition_val in valid_conditions:
            machines = machines.filter(condition=condition_val)
            active_filters.append(('Condition', valid_conditions[condition_val]))
        else:
            filter_errors.append('Selected condition is invalid.')
            condition_val = ''

    if sort_key not in SORT_OPTIONS:
        sort_key = 'latest'
    tiebreaker = 'id' if sort_key == 'oldest' else '-id'
    machines = machines.order_by(SORT_OPTIONS[sort_key], tiebreaker)

    paginator = Paginator(machines, MACHINERY_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)
    preserved_query = query_params.urlencode()

    categories = MachineryCategory.objects.filter(is_active=True)

    return {
        'machines': page_obj,
        'page_obj': page_obj,
        'total_results': paginator.count,
        'categories': categories,
        'active_category': selected_category,
        'condition_choices': Machinery.CONDITION_CHOICES,
        'filter_errors': filter_errors,
        'active_filters': active_filters,
        'has_active_filters': bool(active_filters) or (sort_key != 'latest') or bool(filter_errors),
        'preserved_query': preserved_query,
        'filter_values': {
            'q': q,
            'category': selected_category.slug if selected_category else '',
            'city': city,
            'state': state,
            'min_price': min_price_raw,
            'max_price': max_price_raw,
            'condition': condition_val,
            'sort': sort_key,
        },
    }


def machinery_list(request):
    context = _filter_and_paginate_machinery(request)
    return render(request, 'machinery/list.html', context)


def category_list(request):
    categories = MachineryCategory.objects.filter(is_active=True).annotate(
        approved_count=Count(
            'machines',
            filter=Q(machines__status='approved'),
        )
    )
    return render(
        request,
        'machinery/category_list.html',
        {'categories': categories},
    )


def category_machinery_list(request, slug):
    active_category = get_object_or_404(MachineryCategory, slug=slug, is_active=True)
    context = _filter_and_paginate_machinery(request, active_category=active_category)
    return render(request, 'machinery/list.html', context)


def machinery_detail(request, slug):
    machinery = get_object_or_404(
        Machinery.objects.select_related('category', 'seller', 'seller__seller_profile')
        .prefetch_related('images'),
        slug=slug,
    )

    if machinery.status != 'approved':
        is_owner = request.user.is_authenticated and request.user == machinery.seller
        is_admin = request.user.is_authenticated and (
            request.user.is_staff or request.user.is_superuser
        )
        if not (is_owner or is_admin):
            raise Http404('Machinery listing not found.')
    else:
        viewed = request.session.get('recently_viewed_machinery', [])
        if machinery.pk in viewed:
            viewed.remove(machinery.pk)
        viewed.insert(0, machinery.pk)
        request.session['recently_viewed_machinery'] = viewed[:6]

    similar_machines = (
        Machinery.objects.filter(status='approved', category=machinery.category)
        .exclude(pk=machinery.pk)
        .select_related('category')
        .prefetch_related('images')[:3]
    )

    seller_profile = getattr(machinery.seller, 'seller_profile', None)
    return render(
        request,
        'machinery/detail.html',
        {
            'machinery': machinery,
            'images': machinery.images.all(),
            'seller_profile': seller_profile,
            'similar_machines': similar_machines,
        },
    )
