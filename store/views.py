from django.shortcuts import render, get_object_or_404, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.urls import reverse
from .models import Product, Category, Cart, CartItem, Address, Order, OrderItem
from .tasks import send_order_confirmation_email
import stripe
import decimal

stripe.api_key = settings.STRIPE_SECRET_KEY

def _get_cart_id(request):
    cart = request.session.session_key
    if not cart:
        cart = request.session.create()
    return cart

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(is_available=True)
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    return render(request, 'store/product_list.html', {'category': category, 'products': products, 'categories': categories})

def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, is_available=True)
    return render(request, 'store/product_detail.html', {'product': product})

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
    except Cart.DoesNotExist:
        cart = Cart.objects.create(cart_id=_get_cart_id(request))
        cart.save()
    
    try:
        cart_item = CartItem.objects.get(product=product, cart=cart)
        cart_item.quantity += 1
        cart_item.save()
    except CartItem.DoesNotExist:
        cart_item = CartItem.objects.create(product=product, quantity=1, cart=cart)
        cart_item.save()
        
    messages.success(request, f"'{product.name}' has been added to your cart.")
    return redirect('store:cart_detail')

def remove_from_cart(request, product_id):
    cart = Cart.objects.get(cart_id=_get_cart_id(request))
    product = get_object_or_404(Product, id=product_id)
    cart_item = CartItem.objects.get(product=product, cart=cart)
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    else:
        cart_item.delete()
    messages.info(request, f"One '{product.name}' has been removed from your cart.")
    return redirect('store:cart_detail')

def cart_detail(request, total=0, quantity=0, cart_items=None):
    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
        cart_items = CartItem.objects.filter(cart=cart, is_active=True)
        for cart_item in cart_items:
            total += (cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity
    except ObjectDoesNotExist:
        pass # Ignore if cart does not exist
    
    context = {
        'total': total,
        'quantity': quantity,
        'cart_items': cart_items
    }
    return render(request, 'store/cart_detail.html', context)

@login_required
def checkout(request):
    total = 0
    quantity = 0
    cart_items = None
    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
        cart_items = CartItem.objects.filter(cart=cart, is_active=True)
        if not cart_items:
            return redirect('pages:home')
        
        for cart_item in cart_items:
            total += (cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity
    except ObjectDoesNotExist:
        return redirect('pages:home')
        
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        address_line_1 = request.POST.get('address_line_1')
        city = request.POST.get('city')
        postal_code = request.POST.get('postal_code')
        payment_method = request.POST.get('payment_method')

        address = Address.objects.create(
            user=request.user,
            full_name=full_name, phone=phone,
            address_line_1=address_line_1, city=city, postal_code=postal_code
        )
        
        order = Order.objects.create(
            user=request.user, shipping_address=address,
            order_total=total, payment_method=payment_method
        )
        
        for item in cart_items:
            OrderItem.objects.create(
                order=order, product=item.product,
                price=item.product.price, quantity=item.quantity
            )

        if payment_method == 'STRIPE':
            try:
                payment_intent = stripe.PaymentIntent.create(
                    amount=int(total * 100),  # Amount in cents
                    currency='usd',
                    description=f'Daraz Clone Order - {order.order_number}',
                    payment_method_types=['card'],
                )
                order.stripe_payment_intent_id = payment_intent['id']
                order.save()
                return redirect(reverse('store:checkout') + f'?client_secret={payment_intent.client_secret}')
            except stripe.error.StripeError as e:
                messages.error(request, f"Something went wrong with payment. {e}")
                order.delete()
                address.delete()
                return redirect('store:checkout')

        elif payment_method == 'COD':
            order.is_ordered = True
            order.payment_status = 'PENDING'
            order.save()
            send_order_confirmation_email.delay(order.id)
            cart.delete()
            return redirect('store:order_success')
            
    # For GET request or if POST fails before redirect
    stripe_client_secret = request.GET.get('client_secret')
    context = {
        'total': total,
        'quantity': quantity,
        'cart_items': cart_items,
        'stripe_public_key': settings.STRIPE_PUBLIC_KEY,
        'client_secret': stripe_client_secret,
    }
    return render(request, 'store/checkout.html', context)


@login_required
def order_success(request):
    # This is a generic success page. You can enhance it to show the specific order details.
    return render(request, 'store/order_success.html')

from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse

@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        return HttpResponse(status=400)
        
    if event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        try:
            order = Order.objects.get(stripe_payment_intent_id=payment_intent['id'])
            order.is_ordered = True
            order.payment_status = 'PAID'
            order.save()
            
            # Send email and clear cart
            send_order_confirmation_email.delay(order.id)
            cart = Cart.objects.get(cartitem__orderitem__order=order)
            cart.delete()
            
        except Order.DoesNotExist:
            pass # Order not found
            
    return HttpResponse(status=200)