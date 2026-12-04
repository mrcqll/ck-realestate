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
    fields = (
        "address", "price", "description", "features", "home_type",
        "neighborhood", "status", "photo_1", "photo_2", "photo_3",
        "photo_4", "is_public", "is_featured",
    )

    @admin.display(description="Featured")
    def featured_label(self, obj):
        if obj.is_featured:
            return format_html('<strong style="color:#08723c">Featured</strong>')
        return "—"