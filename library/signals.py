from django.contrib.auth.models import Group
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def create_library_roles(sender, **kwargs):
    if sender.label == "library":
        Group.objects.get_or_create(name="Librarian")
        Group.objects.get_or_create(name="Administrator")
