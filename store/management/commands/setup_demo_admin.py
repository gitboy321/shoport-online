import os
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand
from django.core.exceptions import ValidationError
class Command(BaseCommand):
    help = 'Create initial demo admin from private environment variable; never reset it.'
    def handle(self, *args, **kwargs):
        user_model=get_user_model()
        if user_model.objects.filter(is_superuser=True).exists():
            return
        password=os.getenv('DEMO_ADMIN_PASSWORD', '')
        if not password:
            self.stdout.write('No demo admin password supplied; skipping admin creation.')
            return
        if user_model.objects.filter(username='shopowner').exists():
            self.stderr.write('shopowner username already exists; admin not created.')
            return
        user=user_model(username='shopowner', is_staff=True, is_superuser=True)
        try:
            validate_password(password, user)
        except ValidationError:
            self.stderr.write('Demo admin password rejected by validation; set a strong unique password.')
            return
        user.set_password(password)
        user.save()
        self.stdout.write('Initial demo admin created.')
