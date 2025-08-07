import os
from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'daraz_clone.settings')

# Create a Celery instance and configure it using the settings from Django.
app = Celery('daraz_clone')

# Load task modules from all registered Django app configs.
# Celery will automatically discover tasks in a file named 'tasks.py' in each app.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps.
app.autodiscover_tasks()