import uuid
from django.db import models
from django.conf import settings
from django.urls import reverse
from django.db.models import Index

class Category(models.Model):
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=200, unique=True)
    class Meta:
        ordering = ('name',)
        verbose_name = 'category'
        verbose_name_plural = 'categories'
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse('store:product_list_by_category', args=[self.slug])

class Product(models.Model):
    category = models.ForeignKey(Category, related_name='products', on_delete=models.CASCADE)
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=200, db_index=True)
    image = models.ImageField(upload_to='products/%Y/%m/%d', blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=200, decimal_places=2)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ('name',)
        indexes =[
            Index(fields=['id','slug']),
            
        ]
    def __str__(self): return self.name
    def get_absolute_url(self): return reverse('store:product_detail', args=[self.id, self.slug])

class Cart(models.Model):
    cart_id = models.CharField(max_length=250, blank=True)
    date_added = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = 'Cart'
        ordering = ['date_added']
    def __str__(self): return self.cart_id

class CartItem(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, null=True)
    quantity = models.IntegerField()
    is_active = models.BooleanField(default=True)
    class Meta:
        db_table = 'CartItem'
    def sub_total(self): return self.product.price * self.quantity
    def __str__(self): return str(self.product)

class Address(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    address_line_1 = models.CharField(max_length=250)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    class Meta:
        verbose_name_plural = "Addresses"
    def __str__(self): return f"{self.full_name}'s Address"

class Order(models.Model):
    PAYMENT_STATUS_CHOICES = (('PENDING', 'Pending'), ('PAID', 'Paid'), ('FAILED', 'Failed'))
    PAYMENT_METHOD_CHOICES = (('COD', 'Cash on Delivery'), ('STRIPE', 'Stripe'))
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    shipping_address = models.ForeignKey(Address, on_delete=models.SET_NULL, null=True)
    order_number = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    order_total = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=250, choices=PAYMENT_STATUS_CHOICES, default='PENDING')
    payment_method = models.CharField(max_length=250, choices=PAYMENT_METHOD_CHOICES)
    stripe_payment_intent_id = models.CharField(max_length=250, blank=True, null=True)
    is_ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return str(self.order_number)

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return str(self.id)
    def sub_total(self): return self.price * self.quantity