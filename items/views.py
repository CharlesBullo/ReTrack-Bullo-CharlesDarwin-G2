from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from organizations.models import Organization
from .forms import ItemForm
from .models import Item


@login_required
def item_create(request, kind):
    if kind not in Item.Kind.values:  # only "lost" or "found"
        raise Http404

    my_orgs = list(Organization.objects.filter(is_active=True, memberships__user=request.user))
    if not my_orgs:
        messages.error(request, "Join or create a group first. Reports are posted inside a group.")
        return redirect("organizations:join")

    # ?org=<slug> pre-selects a group; if the user is in only one group, pre-select it
    initial = {}
    requested_slug = request.GET.get("org", "")
    org = next((candidate for candidate in my_orgs if candidate.slug == requested_slug), None)
    if org is None and len(my_orgs) == 1:
        org = my_orgs[0]
    if org:
        initial["organization"] = org

    form = ItemForm(request.POST or None, request.FILES or None, user=request.user, initial=initial)
    if request.method == "POST":
        if form.is_valid():
            item = form.save(commit=False)
            item.kind = kind
            item.reporter = request.user  # never trust the client for this
            item.save()
            messages.success(request, "Your report has been posted.")
            return redirect(item)
        messages.error(request, "We couldn't post your report. Fix the highlighted fields.")
    return render(request, "items/form.html", {"form": form, "kind": kind})


@login_required
def item_detail(request, pk):
    item = get_object_or_404(
        Item.objects.visible_to(request.user).select_related("category", "reporter"), pk=pk
    )
    can_resolve = item.reporter_id == request.user.id
    return render(request, "items/detail.html", {"item": item, "can_resolve": can_resolve})


@login_required
@require_POST
def item_mark_found(request, pk):
    """The reporter marks their own report as found/returned. This deletes it for good."""
    item = get_object_or_404(Item.objects.visible_to(request.user), pk=pk)
    if item.reporter_id != request.user.id:
        raise Http404  # only the person who posted it can remove it
    org = item.organization
    if item.photo:
        item.photo.delete(save=False)  # remove the image file from media/ too
    item.delete()
    messages.success(request, "Marked as found. The report has been removed.")
    return redirect(org) if org else redirect("accounts:dashboard")