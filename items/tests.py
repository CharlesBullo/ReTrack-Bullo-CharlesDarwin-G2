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