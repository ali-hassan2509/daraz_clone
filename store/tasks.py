from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from .models import Order

@shared_task
def send_order_confirmation_email(order_id):
    try:
        order = Order.objects.get(id=order_id)
        subject = f'Daraz Clone - Order Confirmation #{order.order_number}'
        recipient = order.user.email
        context = {'order': order, 'user': order.user}
        html_message = render_to_string('store/emails/order_confirmation.html', context)
        plain_message = render_to_string('store/emails/order_confirmation.txt', context)
        
        send_mail(subject, plain_message, settings.DEFAULT_FROM_EMAIL, [recipient], html_message=html_message)
        return f"Successfully sent email for order {order_id}"
    except Order.DoesNotExist:
        return f"Error: Order with ID {order_id} does not exist."
    except Exception as e:
        return f"Error sending email for order {order_id}: {str(e)}"