from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from organizations.models import Organization          # new
from .forms import ItemForm
from .models import Item


@login_required
def item_create(request, kind):
    if kind not in Item.Kind.values:  # only "lost" or "found"
        raise Http404

    # new: ?org=<slug> pre-selects a group, but only one the user belongs to
    initial = {}
    org = Organization.objects.filter(
        slug=request.GET.get("org", ""), is_active=True, memberships__user=request.user
    ).first()
    if org:
        initial["organization"] = org

    form = ItemForm(request.POST or None, request.FILES or None, user=request.user, initial=initial)  # changed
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
    item = get_object_or_404(                           # changed
        Item.objects.visible_to(request.user).select_related("category", "reporter"), pk=pk
    )
    return render(request, "items/detail.html", {"item": item})