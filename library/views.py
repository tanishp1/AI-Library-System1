from collections import Counter
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import BookForm, CategoryForm, IssueForm, MemberForm, RegisterForm
from .models import Book, Category, Fine, IssueRecord, MemberProfile, Recommendation, Reservation

User = get_user_model()


def is_library_staff(user):
    return user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name__in=["Librarian", "Administrator"]).exists()
    )


def staff_required(view_func):
    from functools import wraps

    @wraps(view_func)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not is_library_staff(request.user):
            messages.error(request, "You do not have permission to access that page.")
            return redirect("dashboard")
        return view_func(request, *args, **kwargs)

    return wrapped


def get_recommendations(member, limit=6):
    if member is None or member.status != MemberProfile.Status.ACTIVE:
        return Book.objects.none()

    borrowed_categories = Counter(
        IssueRecord.objects.filter(member=member).values_list("book__category_id", flat=True)
    )
    preferred = set(member.preferred_categories.values_list("id", flat=True))
    already_read = IssueRecord.objects.filter(member=member).values("book_id")
    candidates = list(
        Book.objects.filter(available_copies__gt=0)
        .exclude(pk__in=already_read)
        .annotate(popularity=Count("issues"))
        .select_related("category")
    )
    scored = []
    for book in candidates:
        score = (
            borrowed_categories[book.category_id] * 3
            + (2 if book.category_id in preferred else 0)
            + min(book.popularity, 10) * 0.1
        )
        scored.append((score, book))
    scored.sort(key=lambda pair: (-pair[0], pair[1].title.casefold()))
    selected = scored[:limit]
    if selected:
        generated_at = timezone.now()
        Recommendation.objects.filter(member=member).exclude(
            book_id__in=[book.pk for _, book in selected]
        ).delete()
        for score, book in selected:
            Recommendation.objects.update_or_create(
                member=member,
                book=book,
                defaults={"score": score, "generated_at": generated_at},
            )
    else:
        Recommendation.objects.filter(member=member).delete()
    return [book for _, book in selected]


def promote_next_reservation(book):
    if book.reservations.filter(status=Reservation.Status.READY).exists():
        return
    if book.available_copies <= 0:
        return
    waiting = (
        Reservation.objects.select_for_update()
        .filter(book=book, status=Reservation.Status.PENDING)
        .order_by("reserved_at", "pk")
        .first()
    )
    if waiting:
        waiting.status = Reservation.Status.READY
        waiting.save(update_fields=["status"])


def home(request):
    query = request.GET.get("q", "").strip()
    books = Book.objects.select_related("category")
    if query:
        books = books.filter(
            Q(title__icontains=query)
            | Q(author__icontains=query)
            | Q(isbn__icontains=query)
            | Q(category__name__icontains=query)
        )
    if request.user.is_authenticated:
        member = MemberProfile.objects.filter(user=request.user).first()
        recommendations = get_recommendations(member) if member else []
    else:
        recommendations = []
    return render(
        request,
        "library/home.html",
        {
            "books": books[:24],
            "categories": Category.objects.all(),
            "query": query,
            "recommendations": recommendations,
        },
    )


@login_required
def dashboard(request):
    member = MemberProfile.objects.filter(user=request.user).first()
    if is_library_staff(request.user):
        context = {
            "member": member,
            "book_count": Book.objects.count(),
            "member_count": MemberProfile.objects.count(),
            "open_loans": IssueRecord.objects.filter(return_date__isnull=True).count(),
            "overdue_loans": IssueRecord.objects.filter(
                return_date__isnull=True, due_date__lt=timezone.localdate()
            ).count(),
            "popular_books": Book.objects.annotate(
                loan_count=Count("issues")
            ).order_by("-loan_count", "title")[:5],
            "recent_loans": IssueRecord.objects.select_related(
                "book", "member__user"
            ).order_by("-issue_date")[:8],
        }
        return render(request, "library/staff_dashboard.html", context)

    if member is None:
        return render(request, "library/dashboard.html", {"member": None})
    context = {
        "member": member,
        "loans": IssueRecord.objects.filter(member=member).select_related(
            "book", "book__category"
        )[:8],
        "open_loans": IssueRecord.objects.filter(
            member=member, return_date__isnull=True
        ).select_related("book"),
        "fines": Fine.objects.filter(issue__member=member, status=Fine.Status.DUE).select_related(
            "issue__book"
        ),
        "recommendations": get_recommendations(member),
        "reservations": Reservation.objects.filter(
            member=member, status__in=[Reservation.Status.PENDING, Reservation.Status.READY]
        ).select_related("book"),
    }
    return render(request, "library/dashboard.html", context)


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Your member account is ready.")
        return redirect("dashboard")
    return render(request, "library/form_page.html", {"form": form, "title": "Create your account"})


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("category"), pk=pk)
    is_reserved = False
    if request.user.is_authenticated:
        member = MemberProfile.objects.filter(user=request.user).first()
        if member:
            is_reserved = Reservation.objects.filter(
                book=book,
                member=member,
                status__in=[Reservation.Status.PENDING, Reservation.Status.READY],
            ).exists()
    return render(
        request,
        "library/book_detail.html",
        {"book": book, "is_reserved": is_reserved, "is_library_staff": is_library_staff(request.user)},
    )


@staff_required
def book_create(request):
    form = BookForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Book added to the catalogue.")
        return redirect("home")
    return render(request, "library/form_page.html", {"form": form, "title": "Add a book"})


@staff_required
def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category added. You can now add books to it.")
        return redirect("book_create")
    return render(
        request,
        "library/form_page.html",
        {"form": form, "title": "Add a category"},
    )


@staff_required
def member_create(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        member = form.save()
        messages.success(request, f"User account created for {member.get_full_name() or member.username}.")
        return redirect("member_list")
    return render(
        request,
        "library/form_page.html",
        {"form": form, "title": "Add a user"},
    )


@staff_required
def book_update(request, pk):
    book = get_object_or_404(Book, pk=pk)
    form = BookForm(request.POST or None, instance=book)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Book details updated.")
        return redirect("book_detail", pk=book.pk)
    return render(request, "library/form_page.html", {"form": form, "title": "Edit book"})


@staff_required
@require_POST
def book_delete(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.issues.exists() or book.reservations.filter(
        status__in=[Reservation.Status.PENDING, Reservation.Status.READY]
    ).exists():
        messages.error(request, "This book has circulation history or active reservations and cannot be deleted.")
    else:
        book.delete()
        messages.success(request, "Book removed from the catalogue.")
    return redirect("home")


@staff_required
def member_list(request):
    query = request.GET.get("q", "").strip()
    members = MemberProfile.objects.select_related("user")
    if query:
        members = members.filter(
            Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__username__icontains=query)
            | Q(user__email__icontains=query)
        )
    return render(request, "library/member_list.html", {"members": members, "query": query})


@staff_required
def member_update(request, pk):
    profile = get_object_or_404(MemberProfile.objects.select_related("user"), pk=pk)
    form = MemberForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Member details updated.")
        return redirect("member_list")
    return render(
        request,
        "library/form_page.html",
        {"form": form, "title": f"Edit member: {profile}"},
    )


@staff_required
def issue_create(request, book_pk=None):
    book = get_object_or_404(Book, pk=book_pk) if book_pk else None
    form = IssueForm(request.POST or None)
    if book:
        form.fields["book"].initial = book
    if request.method == "POST" and form.is_valid():
        member = form.cleaned_data["member"]
        selected_book = book or form.cleaned_data["book"]
        return_to_form = (
            redirect("issue_book", book_pk=selected_book.pk)
            if book
            else redirect("issue_create")
        )
        with transaction.atomic():
            selected_book = Book.objects.select_for_update().get(pk=selected_book.pk)
            if member.status != MemberProfile.Status.ACTIVE or not member.user.is_active:
                messages.error(request, "This membership is inactive.")
                return return_to_form
            active_count = IssueRecord.objects.filter(
                member=member, return_date__isnull=True
            ).count()
            if active_count >= settings.MAX_ACTIVE_LOANS:
                messages.error(request, f"A member may have at most {settings.MAX_ACTIVE_LOANS} active loans.")
                return return_to_form
            if selected_book.available_copies < 1:
                messages.error(request, "No copies of this book are currently available.")
                return return_to_form
            ready = Reservation.objects.select_for_update().filter(
                book=selected_book, status=Reservation.Status.READY
            ).first()
            if ready and ready.member_id != member.pk:
                messages.error(request, "A copy is being held for a member with a ready reservation.")
                return return_to_form
            if ready is None and selected_book.reservations.filter(
                status=Reservation.Status.PENDING
            ).exists():
                messages.error(request, "A reservation is waiting for this book.")
                return return_to_form
            today = timezone.localdate()
            IssueRecord.objects.create(
                book=selected_book,
                member=member,
                issue_date=today,
                due_date=today + timedelta(days=settings.LOAN_PERIOD_DAYS),
            )
            selected_book.available_copies -= 1
            selected_book.save(update_fields=["available_copies"])
            if ready:
                ready.status = Reservation.Status.FULFILLED
                ready.save(update_fields=["status"])
            promote_next_reservation(selected_book)
        messages.success(request, f"{selected_book.title} issued to {member}.")
        return redirect("issue_list")
    return render(
        request,
        "library/issue_form.html",
        {
            "form": form,
            "book": book,
            "title": "Issue a book",
            "loan_days": settings.LOAN_PERIOD_DAYS,
        },
    )


@login_required
def issue_list(request):
    if is_library_staff(request.user):
        loans = IssueRecord.objects.select_related("book", "member__user")
    else:
        member = MemberProfile.objects.filter(user=request.user).first()
        if member is None:
            loans = IssueRecord.objects.none()
        else:
            loans = IssueRecord.objects.filter(member=member).select_related("book")
    return render(request, "library/issue_list.html", {"loans": loans})


@staff_required
@require_POST
def issue_return(request, pk):
    with transaction.atomic():
        issue = get_object_or_404(
            IssueRecord.objects.select_for_update().select_related("book", "member__user"),
            pk=pk,
        )
        if issue.return_date is not None:
            messages.error(request, "This book has already been returned.")
            return redirect("issue_list")
        today = timezone.localdate()
        issue.return_date = today
        issue.save(update_fields=["return_date"])
        book = Book.objects.select_for_update().get(pk=issue.book_id)
        book.available_copies += 1
        book.save(update_fields=["available_copies"])
        overdue_days = max((today - issue.due_date).days, 0)
        if overdue_days:
            Fine.objects.update_or_create(
                issue=issue,
                defaults={
                    "amount": Decimal(str(settings.DAILY_FINE)) * overdue_days,
                    "status": Fine.Status.DUE,
                    "paid_at": None,
                },
            )
        promote_next_reservation(book)
    if overdue_days:
        messages.success(request, f"Book returned. Late fine: {Decimal(str(settings.DAILY_FINE)) * overdue_days:.2f}.")
    else:
        messages.success(request, "Book returned on time.")
    return redirect("issue_list")


@login_required
def reservation_create(request, book_pk):
    if request.method != "POST":
        return redirect("book_detail", pk=book_pk)
    member = MemberProfile.objects.filter(user=request.user).first()
    if member is None:
        messages.error(request, "Only registered library members can reserve books.")
        return redirect("book_detail", pk=book_pk)
    if member.status != MemberProfile.Status.ACTIVE:
        messages.error(request, "Your membership is inactive.")
        return redirect("book_detail", pk=book_pk)
    with transaction.atomic():
        book = Book.objects.select_for_update().get(pk=book_pk)
        if book.available_copies > 0:
            messages.error(request, "A copy is available now; you can borrow it instead.")
        elif Reservation.objects.filter(
            book=book,
            member=member,
            status__in=[Reservation.Status.PENDING, Reservation.Status.READY],
        ).exists():
            messages.error(request, "You already have an active reservation for this book.")
        else:
            Reservation.objects.create(book=book, member=member)
            messages.success(request, "Reservation added to the waiting list.")
    return redirect("book_detail", pk=book_pk)


@login_required
def fine_list(request):
    if is_library_staff(request.user):
        fines = Fine.objects.select_related("issue__book", "issue__member__user")
    else:
        member = MemberProfile.objects.filter(user=request.user).first()
        fines = Fine.objects.filter(issue__member=member) if member else Fine.objects.none()
        fines = fines.select_related("issue__book")
    return render(request, "library/fine_list.html", {"fines": fines})


@staff_required
@require_POST
def fine_update(request, pk):
    fine = get_object_or_404(Fine, pk=pk)
    action = request.POST.get("action")
    if action == "paid":
        fine.status = Fine.Status.PAID
        fine.paid_at = timezone.now()
    elif action == "waived":
        fine.status = Fine.Status.WAIVED
        fine.paid_at = None
    else:
        messages.error(request, "Choose a valid fine action.")
        return redirect("fine_list")
    fine.save(update_fields=["status", "paid_at"])
    messages.success(request, f"Fine marked {fine.get_status_display().lower()}.")
    return redirect("fine_list")


@staff_required
def reports(request):
    return render(
        request,
        "library/reports.html",
        {
            "total_books": Book.objects.count(),
            "total_members": MemberProfile.objects.count(),
            "open_loans": IssueRecord.objects.filter(return_date__isnull=True).count(),
            "overdue_loans": IssueRecord.objects.filter(
                return_date__isnull=True, due_date__lt=timezone.localdate()
            ).select_related("book", "member__user"),
            "popular_books": Book.objects.annotate(
                loan_count=Count("issues")
            ).order_by("-loan_count", "title")[:10],
            "unpaid_fines": Fine.objects.filter(status=Fine.Status.DUE).select_related(
                "issue__member__user", "issue__book"
            ),
        },
    )
