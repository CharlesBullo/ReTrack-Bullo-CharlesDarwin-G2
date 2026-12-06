from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.db.models import Q

from items.models import Item

from .forms import JoinForm, OrganizationForm
from .models import Membership, Organization, new_join_code


def _membership_or_404(user, slug):
    """Non-members get a 404 so private groups don't leak their existence."""
    return get_object_or_404(
        Membership.objects.select_related("organization"),
        organization__slug=slug, organization__is_active=True, user=user,
    )


@login_required
def org_list(request):
    memberships = Membership.objects.filter(
        user=request.user, organization__is_active=True
    ).select_related("organization")
    return render(request, "organizations/list.html", {"memberships": memberships})


@login_required
def org_create(request):
    form = OrganizationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            org = form.save(commit=False)
            org.created_by = request.user
            org.save()
            Membership.objects.create(organization=org, user=request.user, role=Membership.Role.OWNER)
        messages.success(request, f"“{org.name}” is ready. Share its join code with your members.")
        return redirect(org)
    return render(request, "organizations/form.html", {"form": form, "title": "Create a group", "button": "Create group"})


@login_required
def org_join(request):
    form = JoinForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        code = form.cleaned_data["code"].strip().upper()
        org = Organization.objects.filter(join_code=code, is_active=True).first()
        if org is None:
            form.add_error("code", "That code isn't valid.")
        else:
            _, created = Membership.objects.get_or_create(organization=org, user=request.user)
            messages.success(request, f"You joined {org.name}." if created else f"You're already in {org.name}.")
            return redirect(org)
    return render(request, "organizations/form.html", {"form": form, "title": "Join a group", "button": "Join"})


@login_required
def org_detail(request, slug):
    membership = _membership_or_404(request.user, slug)
    org = membership.organization

    kind = request.GET.get("kind", "lost")
    if kind not in ("lost", "found", "all"):
        kind = "lost"
    q = request.GET.get("q", "").strip()

    items = org.items.filter(status=Item.Status.OPEN).select_related("category")
    if kind != "all":
        items = items.filter(kind=kind)
    if q:
        items = items.filter(
            Q(title__icontains=q) | Q(description__icontains=q)
            | Q(location__icontains=q) | Q(category__name__icontains=q)
        )
    page = Paginator(items, 12).get_page(request.GET.get("page"))
    return render(request, "organizations/detail.html", {
        "org": org, "membership": membership, "can_manage": membership.can_manage,
        "page": page, "q": q, "kind": kind,
    })


@login_required
@require_POST
def org_leave(request, slug):
    membership = _membership_or_404(request.user, slug)
    org = membership.organization
    other_owners = Membership.objects.filter(organization=org, role=Membership.Role.OWNER).exclude(pk=membership.pk)
    if membership.role == Membership.Role.OWNER and not other_owners.exists():
        messages.error(request, "You're the only owner. Make someone else an owner in /admin/ before leaving.")
        return redirect(org)
    membership.delete()
    messages.success(request, f"You left {org.name}.")
    return redirect("organizations:list")


@login_required
@require_POST
def org_reset_code(request, slug):
    membership = _membership_or_404(request.user, slug)
    if membership.can_manage:
        org = membership.organization
        org.join_code = new_join_code()
        org.save(update_fields=["join_code"])
        messages.success(request, "New join code created. The old one no longer works.")
    return redirect(membership.organization)