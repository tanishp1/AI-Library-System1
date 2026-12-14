from django.contrib import admin

from .models import Book, Category, Fine, IssueRecord, MemberProfile, Recommendation, Reservation


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("name", "description")


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "category", "available_copies", "total_copies")
    list_filter = ("category",)
    search_fields = ("title", "author", "isbn")


@admin.register(MemberProfile)
class MemberProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "join_date", "status")
    list_filter = ("status", "join_date")
    search_fields = ("user__username", "user__first_name", "user__last_name", "user__email")


@admin.register(IssueRecord)
class IssueRecordAdmin(admin.ModelAdmin):
    list_display = ("book", "member", "issue_date", "due_date", "return_date")
    list_filter = ("issue_date", "due_date", "return_date")
    search_fields = ("book__title", "member__user__username", "member__user__email")


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("book", "member", "reserved_at", "status")
    list_filter = ("status", "reserved_at")
    search_fields = ("book__title", "member__user__username")


@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ("issue", "amount", "status", "paid_at")
    list_filter = ("status",)


@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ("member", "book", "score", "generated_at")
    list_filter = ("generated_at",)
    search_fields = ("member__user__username", "book__title")
