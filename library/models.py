from django.conf import settings
from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class MemberProfile(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="member_profile"
    )
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    join_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    preferred_categories = models.ManyToManyField(Category, blank=True, related_name="interested_members")

    class Meta:
        ordering = ["user__last_name", "user__first_name", "user__username"]

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=160)
    isbn = models.CharField(max_length=20, blank=True, null=True, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="books")
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title", "author"]

    def __str__(self):
        return self.title


class IssueRecord(models.Model):
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="issues")
    member = models.ForeignKey(MemberProfile, on_delete=models.PROTECT, related_name="issues")
    issue_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-issue_date", "-pk"]
        indexes = [
            models.Index(fields=["return_date", "due_date"], name="issue_return_due_idx"),
            models.Index(fields=["member", "return_date"], name="issue_member_open_idx"),
        ]

    def __str__(self):
        return f"{self.book} — {self.member}"

    @property
    def is_overdue(self):
        return self.return_date is None and self.due_date < timezone.localdate()


class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Waiting"
        READY = "ready", "Ready for pickup"
        FULFILLED = "fulfilled", "Fulfilled"
        CANCELLED = "cancelled", "Cancelled"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reservations")
    member = models.ForeignKey(MemberProfile, on_delete=models.CASCADE, related_name="reservations")
    reserved_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)

    class Meta:
        ordering = ["reserved_at", "pk"]

    def __str__(self):
        return f"{self.book} — {self.member} ({self.get_status_display()})"


class Fine(models.Model):
    class Status(models.TextChoices):
        DUE = "due", "Due"
        PAID = "paid", "Paid"
        WAIVED = "waived", "Waived"

    issue = models.OneToOneField(IssueRecord, on_delete=models.CASCADE, related_name="fine")
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.DUE)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.amount} — {self.issue.member}"


class Recommendation(models.Model):
    member = models.ForeignKey(
        MemberProfile, on_delete=models.CASCADE, related_name="recommendations"
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="recommendations")
    score = models.FloatField()
    generated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-score", "book__title"]
        constraints = [
            models.UniqueConstraint(fields=["member", "book"], name="unique_member_book_recommendation")
        ]

    def __str__(self):
        return f"{self.book} for {self.member}"
