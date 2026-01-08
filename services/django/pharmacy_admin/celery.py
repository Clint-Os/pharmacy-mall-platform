"""
Celery configuration for pharmacy_admin project.
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pharmacy_admin.settings')

app = Celery('pharmacy_admin')

# Load task modules from all registered Django apps
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()

# Periodic tasks
app.conf.beat_schedule = {
    'check-prescription-expiry': {
        'task': 'compliance.tasks.check_prescription_expiry',
        'schedule': crontab(hour=0, minute=0),  # Daily at midnight
    },
    'check-inventory-expiry': {
        'task': 'tenants.tasks.check_inventory_expiry',
        'schedule': crontab(hour=1, minute=0),  # Daily at 1 AM
    },
    'generate-compliance-report': {
        'task': 'compliance.tasks.generate_daily_compliance_report',
        'schedule': crontab(hour=6, minute=0),  # Daily at 6 AM
    },
    'cleanup-old-audit-logs': {
        'task': 'compliance.tasks.cleanup_old_audit_logs',
        'schedule': crontab(day_of_month=1, hour=2, minute=0),  # First day of month at 2 AM
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
