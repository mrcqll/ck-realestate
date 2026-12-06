from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.conf import settings
from django.shortcuts import redirect, render
from django.views.static import serve

from .forms import ListingForm
from .models import Listing


def home(request):
    featured = Listing.objects.filter(
        is_featured=True,
        status="AVAILABLE",
        is_public=True,
    ).first()
    return render(request, "properties/home.html", {
        "logged_out": request.GET.get("logged_out") == "1",
        "featured": featured,
    })


@staff_member_required
@permission_required("properties.add_listing", raise_exception=True)
def add_listing(request):
    if request.method == "POST":
        form = ListingForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Listing added successfully.")
            return redirect("add_listing")
    else:
        form = ListingForm()
    return render(request, "properties/add_listing.html", {"form": form})


@staff_member_required
@permission_required("properties.view_listing", raise_exception=True)
def listing_media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT, show_indexes=False)
