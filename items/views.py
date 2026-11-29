from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from organizations.models import Organization
from .forms import ItemForm
from .models import Item


@login_required
def item_create(request, kind):
    if kind not in Item.Kind.values:  # only "lost" or "found"
        raise Http404

    my_orgs = Organization.objects.filter(is_active=True, memberships__user=request.user)
    if not my_orgs.exists():
        messages.error(request, "Join or create a group first. Reports are posted inside a group.")
        return redirect("organizations:join")

    # ?org=<slug> pre-selects a group; if the user is in only one group, pre-select it
    initial = {}
    org = my_orgs.filter(slug=request.GET.get("org", "")).first()
    if org is None and my_orgs.count() == 1:
        org = my_orgs.first()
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
    return render(request, "items/detail.html", {"item": item})