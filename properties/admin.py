from django.contrib import admin
from django.utils.html import format_html

from .models import Listing


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "address", "price", "status", "is_public",
        "is_featured", "featured_label",
    )
    list_filter = ("status", "is_public", "is_featured", "home_type")
    search_fields = ("address", "neighborhood", "description")
    list_editable = ("status", "is_public", "is_featured")
    actions = ("feature_on_homepage",)
    fields = (
        ("address", "price", "status"),
        ("home_type", "neighborhood", "is_public"),
        ("description", "features"),
        ("photo_1", "photo_2"),
        ("photo_3", "photo_4"),
        ("is_featured",),
    )

    @admin.display(description="Featured")
    def featured_label(self, obj):
        if obj.is_featured:
            return format_html('<strong style="color:#08723c">Featured</strong>')
        return "—"

    @admin.action(description="Feature selected property on homepage")
    def feature_on_homepage(self, request, queryset):
        listing = queryset.filter(status="AVAILABLE", is_public=True).order_by("pk").last()
        if listing is None:
            self.message_user(request, "Only available, publicly visible listings can be featured.", level="WARNING")
            return
        listing.is_featured = True
        listing.save()
        self.message_user(request, f"{listing.address} is now featured.")