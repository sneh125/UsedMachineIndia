from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required
from enquiries.models import Enquiry
from machinery.models import Machinery, MachineryCategory

from .forms import AdminMachineryEditForm, CategoryForm

User = get_user_model()
ITEMS_PER_PAGE = 10


def _paginate(request, queryset):
    paginator = Paginator(queryset, ITEMS_PER_PAGE)
    return paginator.get_page(request.GET.get('page'))


def _preserved_query(request):
    params = request.GET.copy()
    params.pop('page', None)
    return params.urlencode()


@admin_required
def management_dashboard(request):
    buyers_qs = User.objects.filter(role='buyer', is_staff=False, is_superuser=False)
    sellers_qs = User.objects.filter(role='seller', is_staff=False, is_superuser=False)
    machinery_qs = Machinery.objects.all()
    enquiries_qs = Enquiry.objects.all()

    context = {
        'total_buyers': buyers_qs.count(),
        'total_sellers': sellers_qs.count(),
        'total_machinery': machinery_qs.count(),
        'pending_machinery': machinery_qs.filter(status='pending').count(),
        'approved_machinery': machinery_qs.filter(status='approved').count(),
        'rejected_machinery': machinery_qs.filter(status='rejected').count(),
        'sold_machinery': machinery_qs.filter(status='sold').count(),
        'total_enquiries': enquiries_qs.count(),
        'pending_enquiries': enquiries_qs.filter(status='pending').count(),
        'responded_enquiries': enquiries_qs.filter(status='responded').count(),
        'recent_machinery': machinery_qs.select_related('category', 'seller')[:5],
        'latest_enquiries': enquiries_qs.select_related('buyer', 'seller', 'machinery')[:5],
        'recent_buyers': buyers_qs.order_by('-date_joined')[:5],
        'recent_sellers': sellers_qs.select_related('seller_profile').order_by('-date_joined')[:5],
    }
    return render(request, 'management/dashboard.html', context)


# ---------------------------------------------------------------------------
# Buyer Management
# ---------------------------------------------------------------------------

@admin_required
def management_buyers(request):
    q = request.GET.get('q', '').strip()
    buyers = User.objects.filter(role='buyer', is_staff=False, is_superuser=False).order_by('-date_joined')
    if q:
        buyers = buyers.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(username__icontains=q)
            | Q(email__icontains=q)
        )
    page_obj = _paginate(request, buyers)
    return render(
        request,
        'management/buyers.html',
        {'buyers': page_obj, 'page_obj': page_obj, 'q': q, 'preserved_query': _preserved_query(request)},
    )


@admin_required
def management_buyer_detail(request, pk):
    buyer = get_object_or_404(User, pk=pk, role='buyer', is_staff=False, is_superuser=False)
    enquiries = Enquiry.objects.filter(buyer=buyer).select_related('machinery', 'seller')[:10]
    return render(
        request,
        'management/buyer_detail.html',
        {'buyer_obj': buyer, 'enquiries': enquiries},
    )


@require_POST
@admin_required
def management_buyer_toggle_status(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if (
        target_user == request.user
        or target_user.is_staff
        or target_user.is_superuser
        or target_user.role != 'buyer'
    ):
        return render(request, 'accounts/access_denied.html', status=403)

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=['is_active'])
    state_label = 'activated' if target_user.is_active else 'deactivated'
    messages.success(request, f'Buyer account "{target_user.username}" has been {state_label}.')
    return redirect('management_buyers')


# ---------------------------------------------------------------------------
# Seller Management
# ---------------------------------------------------------------------------

@admin_required
def management_sellers(request):
    q = request.GET.get('q', '').strip()
    sellers = (
        User.objects.filter(role='seller', is_staff=False, is_superuser=False)
        .select_related('seller_profile')
        .order_by('-date_joined')
    )
    if q:
        sellers = sellers.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(username__icontains=q)
            | Q(email__icontains=q)
            | Q(seller_profile__business_name__icontains=q)
        )
    page_obj = _paginate(request, sellers)
    return render(
        request,
        'management/sellers.html',
        {'sellers': page_obj, 'page_obj': page_obj, 'q': q, 'preserved_query': _preserved_query(request)},
    )


@admin_required
def management_seller_detail(request, pk):
    seller = get_object_or_404(
        User.objects.select_related('seller_profile'),
        pk=pk,
        role='seller',
        is_staff=False,
        is_superuser=False,
    )
    seller_profile = getattr(seller, 'seller_profile', None)
    machinery_count = Machinery.objects.filter(seller=seller).count()
    enquiry_count = Enquiry.objects.filter(seller=seller).count()
    recent_machinery = Machinery.objects.filter(seller=seller).select_related('category')[:10]
    return render(
        request,
        'management/seller_detail.html',
        {
            'seller_obj': seller,
            'seller_profile': seller_profile,
            'machinery_count': machinery_count,
            'enquiry_count': enquiry_count,
            'recent_machinery': recent_machinery,
        },
    )


@require_POST
@admin_required
def management_seller_toggle_status(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if (
        target_user == request.user
        or target_user.is_staff
        or target_user.is_superuser
        or target_user.role != 'seller'
    ):
        return render(request, 'accounts/access_denied.html', status=403)

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=['is_active'])
    state_label = 'activated' if target_user.is_active else 'deactivated'
    messages.success(request, f'Seller account "{target_user.username}" has been {state_label}.')
    return redirect('management_sellers')


# ---------------------------------------------------------------------------
# Machinery Management
# ---------------------------------------------------------------------------

@admin_required
def management_machinery_list(request):
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip().lower()
    category_slug = request.GET.get('category', '').strip()

    machines = Machinery.objects.select_related('category', 'seller', 'seller__seller_profile').prefetch_related('images')

    if q:
        machines = machines.filter(
            Q(title__icontains=q)
            | Q(brand__icontains=q)
            | Q(model_number__icontains=q)
            | Q(seller__username__icontains=q)
            | Q(seller__first_name__icontains=q)
            | Q(seller__last_name__icontains=q)
        )

    valid_statuses = dict(Machinery.STATUS_CHOICES)
    if status_filter in valid_statuses:
        machines = machines.filter(status=status_filter)
    else:
        status_filter = ''

    if category_slug:
        machines = machines.filter(category__slug=category_slug)

    page_obj = _paginate(request, machines)
    categories = MachineryCategory.objects.all()
    return render(
        request,
        'management/machinery_list.html',
        {
            'machines': page_obj,
            'page_obj': page_obj,
            'categories': categories,
            'status_choices': Machinery.STATUS_CHOICES,
            'q': q,
            'status_filter': status_filter,
            'category_slug': category_slug,
            'preserved_query': _preserved_query(request),
        },
    )


@admin_required
def management_machinery_detail(request, pk):
    machinery = get_object_or_404(
        Machinery.objects.select_related('category', 'seller', 'seller__seller_profile').prefetch_related('images'),
        pk=pk,
    )
    return render(
        request,
        'management/machinery_detail.html',
        {
            'machinery': machinery,
            'images': machinery.images.all(),
            'seller_profile': getattr(machinery.seller, 'seller_profile', None),
        },
    )


@require_POST
@admin_required
def management_machinery_approve(request, pk):
    machinery = get_object_or_404(Machinery, pk=pk)
    machinery.status = 'approved'
    machinery.rejection_reason = ''
    machinery.save(update_fields=['status', 'rejection_reason', 'updated_at'])
    messages.success(request, f'"{machinery.title}" has been approved.')
    return redirect('management_machinery_detail', pk=machinery.pk)


@require_POST
@admin_required
def management_machinery_reject(request, pk):
    machinery = get_object_or_404(Machinery, pk=pk)
    reason = request.POST.get('rejection_reason', '').strip()
    machinery.status = 'rejected'
    machinery.rejection_reason = reason
    machinery.save(update_fields=['status', 'rejection_reason', 'updated_at'])
    messages.warning(request, f'"{machinery.title}" has been rejected.')
    return redirect('management_machinery_detail', pk=machinery.pk)


@require_POST
@admin_required
def management_machinery_mark_sold(request, pk):
    machinery = get_object_or_404(Machinery, pk=pk)
    machinery.status = 'sold'
    machinery.save(update_fields=['status', 'updated_at'])
    messages.info(request, f'"{machinery.title}" has been marked as Sold.')
    return redirect('management_machinery_detail', pk=machinery.pk)


@admin_required
def management_machinery_edit(request, pk):
    machinery = get_object_or_404(Machinery, pk=pk)
    if request.method == 'POST':
        form = AdminMachineryEditForm(request.POST, instance=machinery)
        if form.is_valid():
            form.save()
            messages.success(request, f'"{machinery.title}" has been updated.')
            return redirect('management_machinery_detail', pk=machinery.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = AdminMachineryEditForm(instance=machinery)
    return render(
        request,
        'management/machinery_edit.html',
        {'form': form, 'machinery': machinery},
    )


@require_POST
@admin_required
def management_machinery_delete(request, pk):
    machinery = get_object_or_404(Machinery, pk=pk)
    title = machinery.title
    machinery.delete()
    messages.success(request, f'Machinery "{title}" has been deleted.')
    return redirect('management_machinery_list')


# ---------------------------------------------------------------------------
# Category Management
# ---------------------------------------------------------------------------

@admin_required
def management_categories(request):
    categories = MachineryCategory.objects.annotate(machine_count=Count('machines')).order_by('name')
    return render(request, 'management/categories.html', {'categories': categories})


@admin_required
def management_category_add(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Category "{category.name}" created successfully.')
            return redirect('management_categories')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CategoryForm()
    return render(request, 'management/category_form.html', {'form': form, 'is_edit': False})


@admin_required
def management_category_edit(request, pk):
    category = get_object_or_404(MachineryCategory, pk=pk)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'Category "{category.name}" updated successfully.')
            return redirect('management_categories')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = CategoryForm(instance=category)
    return render(
        request,
        'management/category_form.html',
        {'form': form, 'category': category, 'is_edit': True},
    )


@require_POST
@admin_required
def management_category_toggle(request, pk):
    category = get_object_or_404(MachineryCategory, pk=pk)
    category.is_active = not category.is_active
    category.save(update_fields=['is_active'])
    state_label = 'activated' if category.is_active else 'deactivated'
    messages.success(request, f'Category "{category.name}" has been {state_label}.')
    return redirect('management_categories')


@require_POST
@admin_required
def management_category_delete(request, pk):
    category = get_object_or_404(MachineryCategory, pk=pk)
    if category.machines.exists():
        messages.error(
            request,
            f'Cannot delete "{category.name}" because it is linked to existing machinery listings. Deactivate it instead.',
        )
        return redirect('management_categories')

    name = category.name
    category.delete()
    messages.success(request, f'Category "{name}" has been deleted.')
    return redirect('management_categories')


# ---------------------------------------------------------------------------
# Enquiry Management
# ---------------------------------------------------------------------------

@admin_required
def management_enquiries(request):
    q = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip().lower()

    enquiries = Enquiry.objects.select_related('buyer', 'seller', 'machinery')
    if q:
        enquiries = enquiries.filter(
            Q(subject__icontains=q)
            | Q(message__icontains=q)
            | Q(buyer__username__icontains=q)
            | Q(seller__username__icontains=q)
            | Q(machinery__title__icontains=q)
        )

    valid_statuses = dict(Enquiry.STATUS_CHOICES)
    if status_filter in valid_statuses:
        enquiries = enquiries.filter(status=status_filter)
    else:
        status_filter = ''

    page_obj = _paginate(request, enquiries)
    return render(
        request,
        'management/enquiries.html',
        {
            'enquiries': page_obj,
            'page_obj': page_obj,
            'status_choices': Enquiry.STATUS_CHOICES,
            'q': q,
            'status_filter': status_filter,
            'preserved_query': _preserved_query(request),
        },
    )


@admin_required
def management_enquiry_detail(request, pk):
    enquiry = get_object_or_404(
        Enquiry.objects.select_related(
            'buyer',
            'seller',
            'seller__seller_profile',
            'machinery',
            'machinery__category',
        ),
        pk=pk,
    )
    return render(request, 'management/enquiry_detail.html', {'enquiry': enquiry})
