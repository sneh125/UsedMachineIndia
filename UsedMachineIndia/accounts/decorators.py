from functools import wraps
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render


def get_dashboard_url_for_user(user):
    """Return the appropriate dashboard URL name for an authenticated user."""
    if user.is_staff or user.is_superuser:
        return 'management_dashboard'
    if getattr(user, 'role', None) == 'seller':
        return 'seller_dashboard'
    if getattr(user, 'role', None) == 'buyer':
        return 'buyer_dashboard'
    return 'home'


def _role_required(allowed_check):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not allowed_check(request.user):
                return render(request, 'accounts/access_denied.html', status=403)
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator


buyer_required = _role_required(
    lambda user: not (user.is_staff or user.is_superuser) and user.role == 'buyer'
)

seller_required = _role_required(
    lambda user: not (user.is_staff or user.is_superuser) and user.role == 'seller'
)

admin_required = _role_required(
    lambda user: user.is_staff or user.is_superuser
)
