from django.contrib import admin
from .models import Category, Product, Address, Order, OrderItem

# Customize how the Category model is displayed in the admin
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    # Automatically generate the slug from the name
    prepopulated_fields = {'slug': ('name',)}
admin.site.register(Category, CategoryAdmin)

# Customize how the Product model is displayed in the admin
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'category', 'is_available', 'created_at')
    list_filter = ('is_available', 'category')
    list_editable = ('price', 'is_available')
    prepopulated_fields = {'slug': ('name',)}
admin.site.register(Product, ProductAdmin)

# Display order items inline within the Order view
class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product']
    readonly_fields = ('product', 'price', 'quantity', 'sub_total')
    extra = 0 # Don't show extra empty forms

# Customize how the Order model is displayed in the admin
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'payment_status', 'payment_method', 'order_total', 'created_at']
    list_filter = ['payment_status', 'is_ordered', 'created_at']
    search_fields = ['order_number', 'user__email']
    list_per_page = 20
    inlines = [OrderItemInline] # Show related order items
    readonly_fields = ('user', 'shipping_address', 'order_total', 'order_number', 'stripe_payment_intent_id')
admin.site.register(Order, OrderAdmin)

# Register the Address model
admin.site.register(Address)
