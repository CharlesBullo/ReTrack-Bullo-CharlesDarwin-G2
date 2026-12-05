from django.contrib import admin

from .models import Category, Item


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "organization", "category", "status", "reporter", "event_date")
    list_filter = ("kind", "status", "organization", "category")
    search_fields = ("title", "location", "reporter__username", "organization__name")
    list_select_related = ("organization", "category", "reporter")


admin.site.register(Category)