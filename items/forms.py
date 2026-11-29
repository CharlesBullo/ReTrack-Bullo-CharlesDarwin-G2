from django import forms
from django.utils import timezone

from .models import Item

from organizations.models import Organization

class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["title", "category", "description", "location", "event_date", "photo", "organization"]
        widgets = {
            "event_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Only groups the user belongs to can be chosen. This also enforces it server-side.
        qs = Organization.objects.none()
        if user is not None:
            qs = Organization.objects.filter(is_active=True, memberships__user=user)
        field = self.fields["organization"]
        field.queryset = qs
        field.label = "Post to"
        field.empty_label = "Everyone (public)"
        field.required = True                      
        field.empty_label = "Choose a group…"      