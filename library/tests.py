from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import BookForm
from .models import Book, Category, Fine, IssueRecord, MemberProfile, Reservation
from .views import get_recommendations

User = get_user_model()


class LibraryWorkflowTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Fiction")
        self.member_user = User.objects.create_user(
            username="reader", password="Strong-pass-123", email="reader@example.com"
        )
        self.member = MemberProfile.objects.create(user=self.member_user)
        self.staff = User.objects.create_user(
            username="librarian", password="Strong-pass-123", email="staff@example.com"
        )
        librarian_group, _ = Group.objects.get_or_create(name="Librarian")
        self.staff.groups.add(librarian_group)

    def create_book(self, *, title="The Green House", copies=1, available=None, category=None):
        return Book.objects.create(
            title=title,
            author="A. Writer",
            category=category or self.category,
            total_copies=copies,
            available_copies=copies if available is None else available,
        )

    @override_settings(DAILY_FINE="1.50", LOAN_PERIOD_DAYS=14, MAX_ACTIVE_LOANS=3)
    def test_staff_issue_and_return_updates_stock_and_calculates_late_fine(self):
        book = self.create_book()
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("issue_create"),
            {"book": book.pk, "member": self.member.pk},
        )
        self.assertRedirects(response, reverse("issue_list"))
        issue = IssueRecord.objects.get(book=book, member=self.member)
        self.assertEqual(issue.due_date, timezone.localdate() + timedelta(days=14))
        book.refresh_from_db()
        self.assertEqual(book.available_copies, 0)

        issue.due_date = timezone.localdate() - timedelta(days=2)
        issue.save(update_fields=["due_date"])
        response = self.client.post(reverse("issue_return", args=[issue.pk]))
        self.assertRedirects(response, reverse("issue_list"))

        issue.refresh_from_db()
        book.refresh_from_db()
        self.assertEqual(issue.return_date, timezone.localdate())
        self.assertEqual(book.available_copies, 1)
        self.assertEqual(Fine.objects.get(issue=issue).amount, Decimal("3.00"))

    def test_member_cannot_issue_book(self):
        book = self.create_book()
        self.client.force_login(self.member_user)

        response = self.client.post(
            reverse("issue_create"),
            {"book": book.pk, "member": self.member.pk},
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(IssueRecord.objects.exists())

    def test_staff_can_add_category_for_new_books(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("category_create"),
            {"name": "Mystery", "description": "Mystery and detective fiction"},
        )

        self.assertRedirects(response, reverse("book_create"))
        self.assertTrue(Category.objects.filter(name="Mystery").exists())

    def test_member_cannot_add_category(self):
        self.client.force_login(self.member_user)

        response = self.client.post(
            reverse("category_create"),
            {"name": "Mystery", "description": ""},
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(Category.objects.filter(name="Mystery").exists())

    def test_staff_can_create_user_with_member_profile(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("member_create"),
            {
                "username": "new-reader",
                "first_name": "New",
                "last_name": "Reader",
                "email": "new-reader@example.com",
                "phone": "555-0100",
                "password1": "Cobalt-Sunset-7392!",
                "password2": "Cobalt-Sunset-7392!",
            },
        )

        self.assertRedirects(response, reverse("member_list"))
        user = User.objects.get(username="new-reader")
        self.assertTrue(user.check_password("Cobalt-Sunset-7392!"))
        self.assertTrue(MemberProfile.objects.filter(user=user, phone="555-0100").exists())

    def test_member_cannot_create_user(self):
        self.client.force_login(self.member_user)

        response = self.client.post(
            reverse("member_create"),
            {
                "username": "unauthorized-reader",
                "first_name": "Unauthorized",
                "last_name": "Reader",
                "email": "unauthorized@example.com",
                "password1": "Cobalt-Sunset-7392!",
                "password2": "Cobalt-Sunset-7392!",
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(User.objects.filter(username="unauthorized-reader").exists())

    def test_member_can_reserve_unavailable_book_only_once(self):
        book = self.create_book(copies=1, available=0)
        self.client.force_login(self.member_user)

        response = self.client.post(reverse("reservation_create", args=[book.pk]))
        self.assertRedirects(response, reverse("book_detail", args=[book.pk]))
        self.assertEqual(
            Reservation.objects.get(book=book, member=self.member).status,
            Reservation.Status.PENDING,
        )

        self.client.post(reverse("reservation_create", args=[book.pk]))
        self.assertEqual(Reservation.objects.filter(book=book, member=self.member).count(), 1)

    def test_returning_a_book_promotes_the_next_reservation(self):
        book = self.create_book(copies=1, available=0)
        issue = IssueRecord.objects.create(
            book=book,
            member=self.member,
            due_date=timezone.localdate() + timedelta(days=7),
        )
        next_user = User.objects.create_user(username="next-reader", password="Strong-pass-123")
        next_member = MemberProfile.objects.create(user=next_user)
        reservation = Reservation.objects.create(book=book, member=next_member)
        self.client.force_login(self.staff)

        response = self.client.post(reverse("issue_return", args=[issue.pk]))

        self.assertRedirects(response, reverse("issue_list"))
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, Reservation.Status.READY)

    def test_recommendations_prioritize_preferred_categories_and_exclude_read_books(self):
        preferred = Category.objects.create(name="Poetry")
        self.member.preferred_categories.add(preferred)
        read_book = self.create_book(title="Already read")
        recommended = self.create_book(title="New poetry", category=preferred)
        IssueRecord.objects.create(
            book=read_book,
            member=self.member,
            due_date=timezone.localdate() + timedelta(days=7),
        )

        result = get_recommendations(self.member)

        self.assertEqual(result, [recommended])

    def test_book_inventory_cannot_be_lowered_below_active_loans(self):
        book = self.create_book(copies=3, available=1)
        form = BookForm(
            data={
                "title": book.title,
                "author": book.author,
                "isbn": "",
                "category": self.category.pk,
                "total_copies": 1,
                "description": "",
            },
            instance=book,
        )

        self.assertFalse(form.is_valid())
        self.assertIn("currently on loan", str(form.errors))

    def test_catalogue_search_page_renders(self):
        self.create_book()

        response = self.client.get(reverse("home"), {"q": "Green"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The Green House")

# Create your tests here.
