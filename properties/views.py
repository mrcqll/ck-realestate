from functools import partial

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.static import serve

from .forms import GeneralInquiryForm, PropertyForm
from .models import Neighborhood, Property, PropertyPhoto, PropertyType

realtor_required = partial(staff_member_required, login_url="realtor_login")


def home(request):
    inquiry_form, inquiry_sent, inquiry_failed = process_general_inquiry(request)
    featured = (
        Property.objects.filter(
            is_featured=True, status=Property.Status.AVAILABLE, is_visible=True
        )
        .select_related("property_type", "neighborhood")
        .prefetch_related("photos", "features")
        .first()
    )
    return render(request, "properties/home.html", {
        "logged_out": request.GET.get("logged_out") == "1",
        "featured": featured,
        "inquiry_form": inquiry_form,
        "inquiry_sent": inquiry_sent,
        "inquiry_failed": inquiry_failed,
    })


@realtor_required
@permission_required("properties.view_property", raise_exception=True)
def realtor_dashboard(request):
    return render(request, "properties/dashboard.html")


@realtor_required
@permission_required("properties.view_property", raise_exception=True)
def manage_listings(request):
    listings = Property.objects.filter(is_visible=True).order_by("-created_at")
    return render(request, "properties/manage_listings.html", {"listings": listings})


@realtor_required
@permission_required("properties.add_property", raise_exception=True)
def add_listing(request):
    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Property added successfully.")
            if request.user.has_perm("properties.view_property"):
                return redirect("manage_listings")
            return redirect("add_listing")
    else:
        form = PropertyForm(user=request.user)
    return render(request, "properties/add_listing.html", {"form": form, "editing": False})


@realtor_required
@permission_required("properties.change_property", raise_exception=True)
def edit_listing(request, pk):
    listing = get_object_or_404(Property, pk=pk, is_visible=True)
    if request.method == "POST":
        form = PropertyForm(request.POST, request.FILES, instance=listing, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Property updated successfully.")
            return redirect("manage_listings")
    else:
        form = PropertyForm(instance=listing, user=request.user)
    return render(request, "properties/add_listing.html", {"form": form, "editing": True})


@require_POST
@realtor_required
@permission_required("properties.change_property", raise_exception=True)
def feature_listing(request, pk):
    listing = get_object_or_404(Property, pk=pk, is_visible=True)
    if listing.status != Property.Status.AVAILABLE:
        messages.error(request, "Only Available properties can be featured on the homepage.")
    else:
        listing.is_featured = True
        listing.save()
        messages.success(request, f"{listing.street_address} is now featured on the homepage.")
    return redirect("manage_listings")


@require_POST
@realtor_required
@permission_required("properties.delete_property", raise_exception=True)
def remove_listing(request, pk):
    listing = get_object_or_404(Property, pk=pk, is_visible=True)
    listing.is_visible = False  # soft delete: the record stays in the database
    listing.save()
    messages.success(request, f"{listing.street_address} was removed from the website.")
    return redirect("manage_listings")


def property_photo(request, photo_id):
    photo = get_object_or_404(PropertyPhoto.objects.select_related("property"), pk=photo_id)
    if not photo.property.is_visible and not request.user.is_staff:
        raise Http404
    return HttpResponse(bytes(photo.photo_data), content_type=photo.photo_mime_type)


@realtor_required
@permission_required("properties.view_property", raise_exception=True)
def listing_media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT, show_indexes=False)


def realtor_profile(request):
    inquiry_form, inquiry_sent, inquiry_failed = process_general_inquiry(request)
    return render(request, "properties/realtor_profile.html", {
        "inquiry_form": inquiry_form,
        "inquiry_sent": inquiry_sent,
        "inquiry_failed": inquiry_failed,
    })


def public_listings(request):
    inquiry_form, inquiry_sent, inquiry_failed = process_general_inquiry(request)
    listings = Property.objects.filter(is_visible=True).select_related("property_type", "neighborhood").prefetch_related("photos", "features").order_by("-created_at")

    property_type = request.GET.get("property_type", "")
    neighborhood = request.GET.get("neighborhood", "")
    price = request.GET.get("price", "")
    if property_type:
        listings = listings.filter(property_type__type_name=property_type)
    if neighborhood:
        listings = listings.filter(neighborhood__neighborhood_name=neighborhood)
    if price == "under300":
        listings = listings.filter(price__lt=300000)
    elif price == "300to500":
        listings = listings.filter(price__gte=300000, price__lt=500000)
    elif price == "500plus":
        listings = listings.filter(price__gte=500000)

    return render(request, "properties/listings.html", {
        "listings": listings,
        "inquiry_form": inquiry_form,
        "inquiry_sent": inquiry_sent,
        "inquiry_failed": inquiry_failed,
        "property_types": PropertyType.objects.order_by("type_name"),
        "neighborhoods": Neighborhood.objects.order_by("neighborhood_name"),
        "selected_property_type": property_type,
        "selected_neighborhood": neighborhood,
        "selected_price": price,
    })


def process_general_inquiry(request):
    if request.method != "POST":
        return GeneralInquiryForm(), False, False

    inquiry_form = GeneralInquiryForm(request.POST)
    if not inquiry_form.is_valid():
        return inquiry_form, False, True

    # UI demonstration: validate and confirm the request without storing or emailing it.
    return GeneralInquiryForm(), True, False