from django.contrib import admin
from django.utils.html import format_html

from .models import Neighborhood, Property, PropertyFeature, PropertyType


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        "street_address", "city", "price", "status",
        "is_visible", "is_featured", "featured_label",
    )
    list_filter = ("status", "is_visible", "is_featured", "property_type", "neighborhood")
    search_fields = ("street_address", "city", "description")
    list_editable = ("status", "is_visible", "is_featured")

    def has_add_permission(self, request):
        return False

    @admin.display(description="Featured")
    def featured_label(self, obj):
        if obj.is_featured:
            return format_html('<strong style="color:#08723c">{}</strong>', "Featured")
        return "—"


admin.site.register(PropertyType)
admin.site.register(Neighborhood)
admin.site.register(PropertyFeature)