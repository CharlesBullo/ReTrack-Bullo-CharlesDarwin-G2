import os
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import Profile
from items.models import Category, Item
from organizations.models import Membership, Organization


class Command(BaseCommand):
    help = "Create or refresh the public demo accounts and sample lost-and-found reports."

    def handle(self, *args, **options):
        admin_password = os.environ.get("DEMO_ADMIN_PASSWORD", "")
        member_password = os.environ.get("DEMO_MEMBER_PASSWORD", "")
        if len(admin_password) < 12 or len(member_password) < 12:
            raise CommandError(
                "Set DEMO_ADMIN_PASSWORD and DEMO_MEMBER_PASSWORD to test passwords "
                "of at least 12 characters."
            )

        User = get_user_model()
        admin = self.ensure_user(User, "demo-admin", "demo-admin@example.invalid", admin_password)
        member = self.ensure_user(User, "demo-member", "demo-member@example.invalid", member_password)

        org, _ = Organization.objects.get_or_create(
            name="ReTrack Demo School",
            defaults={"kind": Organization.Kind.SCHOOL, "created_by": admin},
        )
        if not org.is_active:
            org.is_active = True
            org.save(update_fields=["is_active"])

        Membership.objects.get_or_create(
            organization=org, user=admin, defaults={"role": Membership.Role.OWNER}
        )
        Membership.objects.get_or_create(
            organization=org, user=member, defaults={"role": Membership.Role.MEMBER}
        )

        bottle_category, _ = Category.objects.get_or_create(name="Bottle")
        umbrella_category, _ = Category.objects.get_or_create(name="Umbrella")
        sample_items = [
            {
                "title": "Demo: blue water bottle",
                "kind": Item.Kind.LOST,
                "category": bottle_category,
                "location": "Library",
                "event_date": timezone.localdate() - timedelta(days=1),
            },
            {
                "title": "Demo: black umbrella found",
                "kind": Item.Kind.FOUND,
                "category": umbrella_category,
                "location": "Main entrance",
                "event_date": timezone.localdate(),
            },
        ]
        for defaults in sample_items:
            title = defaults.pop("title")
            Item.objects.get_or_create(
                title=title,
                reporter=member,
                organization=org,
                defaults=defaults,
            )

        self.stdout.write(self.style.SUCCESS("Demo accounts, group, and sample reports are ready."))
        self.stdout.write("Usernames: demo-admin, demo-member")

    @staticmethod
    def ensure_user(User, username, email, password):
        user = User.objects.filter(username=username).first()
        if user is None:
            user = User.objects.create_user(username=username, email=email, password=password)
        else:
            user.email = email
            user.set_password(password)
            user.save(update_fields=["email", "password"])

        profile, _ = Profile.objects.get_or_create(user=user)
        role = Profile.Role.ADMIN if username == "demo-admin" else Profile.Role.MEMBER
        if profile.role != role:
            profile.role = role
            profile.save(update_fields=["role"])
        return user
