from django.urls import path

from . import auth_views, views

urlpatterns = [
    path("", views.home, name="home"),
    path("realtor/login/", auth_views.realtor_login, name="realtor_login"),
    path("realtor/dashboard/", views.realtor_dashboard, name="realtor_dashboard"),
    path("listings/manage/", views.manage_listings, name="manage_listings"),
    path("listings/add/", views.add_listing, name="add_listing"),
    path("listings/<int:pk>/edit/", views.edit_listing, name="edit_listing"),
    path("listings/<int:pk>/feature/", views.feature_listing, name="feature_listing"),
    path("listings/<int:pk>/remove/", views.remove_listing, name="remove_listing"),
    path("photos/<int:photo_id>/", views.property_photo, name="property_photo"),
    path("realtor/profile/", views.realtor_profile, name="realtor_profile"),
    path("listings/<int:pk>/", views.property_details, name="property_details"),
    path("listings/", views.public_listings, name="public_listings"),
]
