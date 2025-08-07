from django.shortcuts import render
from store.models import Product, Category

def home(request):
    """
    View for the homepage.
    It fetches all available products and categories to display.
    """
    # Get all products that are marked as available.
    products = Product.objects.filter(is_available=True)
    
    # Get all categories to display in the navigation or sidebar.
    categories = Category.objects.all()
    
    # Create the context dictionary to pass data to the template.
    context = {
        'products': products,
        'categories': categories,
    }
    
    # Render the homepage template with the context data.
    return render(request, 'pages/home.html', context)
