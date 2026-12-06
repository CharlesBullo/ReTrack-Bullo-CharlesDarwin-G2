from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.utils.text import slugify

JOIN_CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I to avoid typos
RESERVED_SLUGS = {"new", "join"}


def new_join_code():
    return get_random_string(8, JOIN_CODE_CHARS)


class Organization(models.Model):
    class Kind(models.TextChoices):
        SCHOOL = "school", "School"
        ORG = "org", "Organization"

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.SCHOOL)
    description = models.TextField(blank=True)
    join_code = models.CharField(max_length=8, unique=True, default=new_join_code, editable=False)
    is_active = models.BooleanField(default=True, help_text="Untick to archive the group and hide its reports.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("organizations:detail", args=[self.slug])

    @property                                                    
    def initials(self):
        words = [w for w in self.name.split() if w]
        return "".join(w[0] for w in words[:2]).upper() or "G"

    @property                                                    
    def color_index(self):
        """0-5, stable per name, used to pick the tile color."""
        return sum(map(ord, self.name)) % 6

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:100] or "group"
            if base in RESERVED_SLUGS:
                base += "-group"
            slug, n = base, 2
            while Organization.objects.filter(slug=slug).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)


class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        MODERATOR = "moderator", "Moderator"
        MEMBER = "member", "Member"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="org_memberships")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["organization", "user"], name="one_membership_per_user_per_org"),
        ]

    def __str__(self):
        return f"{self.user} in {self.organization} ({self.role})"

    @property
    def can_manage(self):
        return self.role in (self.Role.OWNER, self.Role.MODERATOR)