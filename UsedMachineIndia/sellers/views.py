from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import seller_required
from enquiries.models import Enquiry
from enquiries.views import seller_enquiry_list
from machinery.forms import (
    MAX_IMAGES_PER_LISTING,
    MachineryForm,
    validate_machinery_image,
)
from machinery.models import Machinery, MachineryImage

from .forms import SellerProfileUpdateForm, SellerUserUpdateForm
from .models import SellerProfile


@seller_required
def seller_dashboard(request):
    seller_profile_obj = getattr(request.user, 'seller_profile', None)
    seller_machines = Machinery.objects.filter(seller=request.user)
    seller_enq_qs = Enquiry.objects.filter(seller=request.user)
    context = {
        'seller_profile': seller_profile_obj,
        'total_listings': seller_machines.count(),
        'pending_listings': seller_machines.filter(status='pending').count(),
        'approved_listings': seller_machines.filter(status='approved').count(),
        'rejected_listings': seller_machines.filter(status='rejected').count(),
        'sold_machinery': seller_machines.filter(status='sold').count(),
        'total_enquiries': seller_enq_qs.count(),
        'pending_enquiries': seller_enq_qs.filter(status='pending').count(),
        'recent_listings': seller_machines.select_related('category')[:5],
        'recent_enquiries': seller_enq_qs.select_related('buyer', 'machinery')[:5],
    }
    return render(request, 'seller/dashboard.html', context)


@seller_required
def seller_profile(request):
    profile_obj, _ = SellerProfile.objects.get_or_create(
        user=request.user,
        defaults={
            'business_name': f'{request.user.username} Enterprises',
            'business_address': '',
            'city': '',
            'state': '',
        },
    )

    if request.method == 'POST':
        user_form = SellerUserUpdateForm(request.POST, instance=request.user)
        profile_form = SellerProfileUpdateForm(
            request.POST,
            request.FILES,
            instance=profile_obj,
        )
        if user_form.is_valid() and profile_form.is_valid():
            with transaction.atomic():
                user_form.save()
                profile_form.save()
            messages.success(request, 'Your seller profile has been updated successfully.')
            return redirect('seller_profile')
        messages.error(request, 'Please correct the errors below.')
    else:
        user_form = SellerUserUpdateForm(instance=request.user)
        profile_form = SellerProfileUpdateForm(instance=profile_obj)

    return render(
        request,
        'seller/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'seller_profile': profile_obj,
        },
    )


@seller_required
def seller_machinery(request):
    listings = (
        Machinery.objects.filter(seller=request.user)
        .select_related('category')
        .prefetch_related('images')
    )
    return render(request, 'seller/my_machinery.html', {'listings': listings})


def _validate_uploaded_images(uploaded_files, existing_count=0):
    errors = []
    if existing_count + len(uploaded_files) > MAX_IMAGES_PER_LISTING:
        errors.append(f'You can upload a maximum of {MAX_IMAGES_PER_LISTING} images per listing.')
        return errors

    for img_file in uploaded_files:
        try:
            validate_machinery_image(img_file)
        except ValidationError as exc:
            errors.extend(exc.messages)
    return errors


@seller_required
def seller_add_machinery(request):
    image_errors = []
    if request.method == 'POST':
        form = MachineryForm(request.POST)
        uploaded_images = request.FILES.getlist('images')
        image_errors = _validate_uploaded_images(uploaded_images)

        if form.is_valid() and not image_errors:
            with transaction.atomic():
                machinery = form.save(commit=False)
                machinery.seller = request.user
                machinery.status = 'pending'
                machinery.save()

                for img_file in uploaded_images:
                    MachineryImage.objects.create(
                        machinery=machinery,
                        image=img_file,
                        alt_text=machinery.title,
                    )
            messages.success(
                request,
                f'"{machinery.title}" has been submitted and is pending admin approval.',
            )
            return redirect('seller_machinery')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = MachineryForm()

    return render(
        request,
        'seller/add_machinery.html',
        {'form': form, 'image_errors': image_errors},
    )


@seller_required
def seller_edit_machinery(request, slug):
    machinery = get_object_or_404(Machinery, slug=slug)
    if machinery.seller != request.user:
        return render(request, 'accounts/access_denied.html', status=403)

    image_errors = []
    if request.method == 'POST':
        form = MachineryForm(request.POST, instance=machinery)
        uploaded_images = request.FILES.getlist('images')
        delete_ids = request.POST.getlist('delete_images')

        remaining_count = machinery.images.exclude(id__in=delete_ids).count()
        image_errors = _validate_uploaded_images(uploaded_images, existing_count=remaining_count)

        if form.is_valid() and not image_errors:
            has_changes = form.has_changed() or bool(uploaded_images) or bool(delete_ids)
            with transaction.atomic():
                updated_machinery = form.save(commit=False)
                if has_changes:
                    updated_machinery.status = 'pending'
                    updated_machinery.rejection_reason = ''
                updated_machinery.save()

                if delete_ids:
                    machinery.images.filter(id__in=delete_ids).delete()

                for img_file in uploaded_images:
                    MachineryImage.objects.create(
                        machinery=updated_machinery,
                        image=img_file,
                        alt_text=updated_machinery.title,
                    )

            messages.success(
                request,
                f'"{updated_machinery.title}" has been updated and set to Pending for review.',
            )
            return redirect('seller_machinery')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = MachineryForm(instance=machinery)

    return render(
        request,
        'seller/edit_machinery.html',
        {
            'form': form,
            'machinery': machinery,
            'existing_images': machinery.images.all(),
            'image_errors': image_errors,
        },
    )


@require_POST
@seller_required
def seller_delete_machinery(request, slug):
    machinery = get_object_or_404(Machinery, slug=slug)
    if machinery.seller != request.user:
        return render(request, 'accounts/access_denied.html', status=403)

    title = machinery.title
    machinery.delete()
    messages.success(request, f'"{title}" has been deleted.')
    return redirect('seller_machinery')


@seller_required
def seller_enquiries(request):
    return seller_enquiry_list(request)
