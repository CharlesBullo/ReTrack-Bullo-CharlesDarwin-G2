from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from items.models import Category, Item

from .models import Membership, Organization


class GroupTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.owner = U.objects.create_user("owner", password="pass12345!")
        self.member = U.objects.create_user("member", password="pass12345!")
        self.outsider = U.objects.create_user("outsider", password="pass12345!")
        self.org = Organization.objects.create(name="Alpha High", created_by=self.owner)
        Membership.objects.create(organization=self.org, user=self.owner, role=Membership.Role.OWNER)
        Membership.objects.create(organization=self.org, user=self.member)
        cat = Category.objects.create(name="Wallet")
        base = dict(kind="lost", category=cat, location="Gym", event_date=date.today(), reporter=self.owner)
        self.private = Item.objects.create(title="Private wallet", organization=self.org, **base)
        self.public = Item.objects.create(title="Public wallet", **base)
        self.cat = cat

    def test_member_can_open_private_report(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.private.get_absolute_url()).status_code, 200)

    def test_outsider_gets_404_on_private_report_and_group(self):
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.private.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(self.org.get_absolute_url()).status_code, 404)

    def test_outsider_can_open_public_report(self):
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.public.get_absolute_url()).status_code, 200)

    def test_join_with_code_is_case_insensitive(self):
        self.client.force_login(self.outsider)
        self.client.post(reverse("organizations:join"), {"code": self.org.join_code.lower()})
        self.assertTrue(Membership.objects.filter(organization=self.org, user=self.outsider).exists())

    def test_wrong_code_does_not_join(self):
        self.client.force_login(self.outsider)
        self.client.post(reverse("organizations:join"), {"code": "WRONG123"})
        self.assertFalse(Membership.objects.filter(organization=self.org, user=self.outsider).exists())

    def test_cannot_post_to_group_you_are_not_in(self):
        self.client.force_login(self.outsider)
        before = Item.objects.count()
        self.client.post(reverse("items:create", args=["lost"]), {
            "title": "Sneaky", "category": self.cat.pk, "location": "Gym",
            "event_date": date.today().isoformat(), "organization": self.org.pk,
        })
        self.assertEqual(Item.objects.count(), before)

    def test_only_owner_cannot_leave(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("organizations:leave", args=[self.org.slug]))
        self.assertTrue(Membership.objects.filter(organization=self.org, user=self.owner).exists())
        