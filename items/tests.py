from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from organizations.models import Membership, Organization

from .models import Category, Item


class ReportItemTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("juan", password="pass12345!")
        self.cat = Category.objects.create(name="Wallet")
        self.org = Organization.objects.create(name="Alpha High")
        Membership.objects.create(organization=self.org, user=self.user, role=Membership.Role.OWNER)
        self.data = {"title": "Black wallet", "category": self.cat.pk, "location": "Library 2F",
                     "event_date": date.today().isoformat(), "organization": self.org.pk}

    def test_login_required(self):
        r = self.client.get(reverse("items:create", args=["lost"]))
        self.assertEqual(r.status_code, 302)

    def test_create_sets_kind_reporter_and_group(self):
        self.client.force_login(self.user)
        r = self.client.post(reverse("items:create", args=["found"]), self.data)
        item = Item.objects.get()
        self.assertRedirects(r, item.get_absolute_url())
        self.assertEqual((item.kind, item.reporter, item.organization), ("found", self.user, self.org))

    def test_bad_kind_404(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("items:create", args=["stolen"])).status_code, 404)

    def test_user_without_group_is_sent_to_join_page(self):
        loner = get_user_model().objects.create_user("loner", password="pass12345!")
        self.client.force_login(loner)
        r = self.client.get(reverse("items:create", args=["lost"]))
        self.assertRedirects(r, reverse("organizations:join"))

    def test_report_without_a_group_is_rejected(self):
        self.client.force_login(self.user)
        data = {k: v for k, v in self.data.items() if k != "organization"}
        self.client.post(reverse("items:create", args=["lost"]), data)
        self.assertEqual(Item.objects.count(), 0)


class MarkFoundTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user("juan", password="pass12345!")
        self.other = User.objects.create_user("maria", password="pass12345!")
        self.org = Organization.objects.create(name="Alpha High")
        Membership.objects.create(organization=self.org, user=self.owner, role=Membership.Role.OWNER)
        Membership.objects.create(organization=self.org, user=self.other, role=Membership.Role.MEMBER)
        cat = Category.objects.create(name="Wallet")
        self.item = Item.objects.create(
            kind="lost", title="Black wallet", category=cat, location="Library",
            event_date=date.today(), reporter=self.owner, organization=self.org,
        )
        self.url = reverse("items:mark_found", args=[self.item.pk])

    def test_reporter_can_mark_found_and_it_is_removed(self):
        self.client.force_login(self.owner)
        r = self.client.post(self.url)
        self.assertRedirects(r, self.org.get_absolute_url())
        self.assertFalse(Item.objects.filter(pk=self.item.pk).exists())

    def test_other_member_cannot_mark_found(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertTrue(Item.objects.filter(pk=self.item.pk).exists())

    def test_get_is_not_allowed(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_login_required(self):
        self.assertEqual(self.client.post(self.url).status_code, 302)