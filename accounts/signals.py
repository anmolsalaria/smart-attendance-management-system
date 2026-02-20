"""
Signals for the accounts app.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def log_user_creation(sender, instance, created, **kwargs):
    """Log when a new user is created."""
    if created:
        logger.info(
            f"New user created: {instance.email} with role {instance.role}"
        )
