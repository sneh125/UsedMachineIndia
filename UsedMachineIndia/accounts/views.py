from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from enquiries.models import Enquiry
from enquiries.views import buyer_enquiry_list
from machinery.models import Machinery

from .decorators import buyer_required, get_dashboard_url_for_user
from .forms import (
    BuyerProfileForm,
    BuyerRegistrationForm,
    CustomPasswordChangeForm,
    LoginForm,
    SellerRegistrationForm,
)


def buyer_register(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_user(request.user))

    if request.method == 'POST':
        form = BuyerRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Buyer account created successfully! Please log in with your credentials.',
            )
            return redirect('login')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = BuyerRegistrationForm()

    return render(request, 'accounts/buyer_register.html', {'form': form})


def seller_register(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_user(request.user))

    if request.method == 'POST':
        form = SellerRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Seller account and business profile created successfully! Please log in.',
            )
            return redirect('login')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = SellerRegistrationForm()

    return render(request, 'accounts/seller_register.html', {'form': form})


def user_login(request):
    if request.user.is_authenticated:
        return redirect(get_dashboard_url_for_user(request.user))

    next_url = request.GET.get('next') or request.POST.get('next', '')

    if request.method == 'POST':
        form = LoginForm(request=request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            if form.cleaned_data.get('remember_me'):
                request.session.set_expiry(1209600)  # 2 weeks
            else:
                request.session.set_expiry(0)  # Expire on browser close

            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')

            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            return redirect(get_dashboard_url_for_user(user))
        messages.error(request, 'Login failed. Please check your credentials.')
    else:
        form = LoginForm(request=request)

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@require_POST
@login_required
def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


class CustomPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    form_class = CustomPasswordChangeForm
    template_name = 'accounts/change_password.html'

    def form_valid(self, form):
        messages.success(self.request, 'Your password has been changed successfully.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(get_dashboard_url_for_user(self.request.user))


@buyer_required
def buyer_dashboard(request):
    buyer_qs = Enquiry.objects.filter(buyer=request.user)
    viewed_ids = request.session.get('recently_viewed_machinery', [])
    viewed_map = {
        m.pk: m
        for m in Machinery.objects.filter(pk__in=viewed_ids, status='approved')
        .select_related('category')
        .prefetch_related('images')
    }
    recently_viewed = [viewed_map[mid] for mid in viewed_ids if mid in viewed_map]

    context = {
        'total_enquiries': buyer_qs.count(),
        'pending_enquiries': buyer_qs.filter(status='pending').count(),
        'completed_enquiries': buyer_qs.filter(status__in=['responded', 'closed']).count(),
        'latest_enquiries': buyer_qs.select_related('machinery', 'seller', 'seller__seller_profile')[:5],
        'recently_viewed': recently_viewed,
    }
    return render(request, 'buyer/dashboard.html', context)


@buyer_required
def buyer_profile(request):
    if request.method == 'POST':
        form = BuyerProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('buyer_profile')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = BuyerProfileForm(instance=request.user)

    return render(request, 'buyer/profile.html', {'form': form})


@buyer_required
def buyer_enquiries(request):
    return buyer_enquiry_list(request)
