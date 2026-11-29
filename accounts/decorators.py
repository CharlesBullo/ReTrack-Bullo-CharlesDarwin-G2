from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .utils import get_profile


def role_required(role):
    """Logged-out users go to login. Users with a different role go back to their own dashboard."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            profile = get_profile(request.user)
            if profile.role != role:
                messages.error(request, "You don't have access to that page.")
                return redirect("accounts:admin_dashboard" if profile.is_admin_role else "accounts:member_dashboard")
            return view(request, *args, **kwargs)

        return login_required(wrapper)

    return decorator
