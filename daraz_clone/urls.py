from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django admin panel
    path('admin/', admin.site.urls),

    # --- THIS IS THE CRUCIAL FIX ---
    # It includes all the URLs for django-allauth, making 'socialaccount_login' available.
    path('accounts/', include('allauth.urls')),

    # URLs for the 'store' app (products, cart, checkout)
    # The empty path '' means these URLs will be checked from the root
    path('', include('store.urls')),

    # URLs for the 'pages' app (homepage)
    path('', include('pages.urls')),
]

# This is a helper for serving media files (product images) during development.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)