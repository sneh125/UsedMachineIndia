from django.contrib import messages
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import buyer_required, seller_required
from machinery.models import Machinery

from .forms import EnquiryCreateForm, SellerEnquiryResponseForm
from .models import Enquiry

ENQUIRIES_PER_PAGE = 10


@buyer_required
def send_enquiry(request, slug):
    machinery = get_object_or_404(
        Machinery.objects.select_related('category', 'seller', 'seller__seller_profile'),
        slug=slug,
    )

    if machinery.status != 'approved':
        raise Http404('Machinery listing not found.')

    if machinery.seller == request.user:
        return render(request, 'accounts/access_denied.html', status=403)

    has_pending_enquiry = Enquiry.objects.filter(
        buyer=request.user,
        machinery=machinery,
        status='pending',
    ).exists()

    if request.method == 'POST':
        if has_pending_enquiry:
            messages.warning(
                request,
                'You already have a pending enquiry for this machine. Please wait for the seller to respond.',
            )
            return redirect('buyer_enquiries')

        form = EnquiryCreateForm(request.POST)
        if form.is_valid():
            enquiry = form.save(commit=False)
            enquiry.buyer = request.user
            enquiry.machinery = machinery
            enquiry.seller = machinery.seller
            enquiry.status = 'pending'
            enquiry.save()
            messages.success(
                request,
                f'Your enquiry for "{machinery.title}" has been sent successfully!',
            )
            return redirect('buyer_enquiries')
        messages.error(request, 'Please correct the errors below.')
    else:
        initial = {}
        if request.user.phone_number:
            initial['phone'] = request.user.phone_number
        form = EnquiryCreateForm(initial=initial)

    seller_profile = getattr(machinery.seller, 'seller_profile', None)
    return render(
        request,
        'enquiries/send_enquiry.html',
        {
            'machinery': machinery,
            'seller_profile': seller_profile,
            'form': form,
            'has_pending_enquiry': has_pending_enquiry,
        },
    )


@buyer_required
def buyer_enquiry_list(request):
    qs = (
        Enquiry.objects.filter(buyer=request.user)
        .select_related('machinery', 'seller', 'seller__seller_profile')
        .prefetch_related('machinery__images')
    )
    paginator = Paginator(qs, ENQUIRIES_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(
        request,
        'enquiries/buyer_enquiries.html',
        {'enquiries': page_obj, 'page_obj': page_obj},
    )


@buyer_required
def buyer_enquiry_detail(request, pk):
    enquiry = get_object_or_404(
        Enquiry.objects.select_related(
            'machinery',
            'machinery__category',
            'seller',
            'seller__seller_profile',
        ).prefetch_related('machinery__images'),
        pk=pk,
    )
    if enquiry.buyer != request.user:
        return render(request, 'accounts/access_denied.html', status=403)

    seller_profile = getattr(enquiry.seller, 'seller_profile', None)
    return render(
        request,
        'enquiries/buyer_detail.html',
        {'enquiry': enquiry, 'seller_profile': seller_profile},
    )


@seller_required
def seller_enquiry_list(request):
    qs = (
        Enquiry.objects.filter(seller=request.user)
        .select_related('buyer', 'machinery')
    )
    paginator = Paginator(qs, ENQUIRIES_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(
        request,
        'enquiries/seller_enquiries.html',
        {'enquiries': page_obj, 'page_obj': page_obj},
    )


@seller_required
def seller_enquiry_detail(request, pk):
    enquiry = get_object_or_404(
        Enquiry.objects.select_related('buyer', 'machinery', 'machinery__category'),
        pk=pk,
    )
    if enquiry.seller != request.user or enquiry.machinery.seller != request.user:
        return render(request, 'accounts/access_denied.html', status=403)

    if request.method == 'POST':
        form = SellerEnquiryResponseForm(request.POST, instance=enquiry)
        if form.is_valid():
            updated_enquiry = form.save(commit=False)
            # Preserve immutable relationships
            updated_enquiry.buyer = enquiry.buyer
            updated_enquiry.seller = enquiry.seller
            updated_enquiry.machinery = enquiry.machinery
            updated_enquiry.save()
            messages.success(
                request,
                f'Response saved and enquiry status updated to {updated_enquiry.get_status_display()}.',
            )
            return redirect('seller_enquiry_detail', pk=enquiry.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        initial_status = enquiry.status if enquiry.status in ('responded', 'closed') else 'responded'
        form = SellerEnquiryResponseForm(
            instance=enquiry,
            initial={'status': initial_status},
        )

    return render(
        request,
        'enquiries/seller_detail.html',
        {'enquiry': enquiry, 'form': form},
    )
