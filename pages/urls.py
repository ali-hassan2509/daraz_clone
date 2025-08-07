from django.urls import path
from . import views

# This defines the app's namespace, used for URL reversing.
app_name = 'pages'

urlpatterns = [
    # The root URL of the site will be handled by the 'home' view.
    path('', views.home, name='home'),
]