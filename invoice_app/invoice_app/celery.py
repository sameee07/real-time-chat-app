import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "invoice_app.settings")

app = Celery("invoice_app")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks(["chat"])
# celery -A invoice_app worker --loglevel=info --pool=solo 
     