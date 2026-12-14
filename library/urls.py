from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("register/", views.register, name="register"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="library/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("books/<int:pk>/", views.book_detail, name="book_detail"),
    path("staff/books/add/", views.book_create, name="book_create"),
    path("staff/categories/add/", views.category_create, name="category_create"),
    path("staff/books/<int:pk>/edit/", views.book_update, name="book_update"),
    path("staff/books/<int:pk>/delete/", views.book_delete, name="book_delete"),
    path("staff/members/", views.member_list, name="member_list"),
    path("staff/members/add/", views.member_create, name="member_create"),
    path("staff/members/<int:pk>/edit/", views.member_update, name="member_update"),
    path("staff/issue/", views.issue_create, name="issue_create"),
    path("books/<int:book_pk>/issue/", views.issue_create, name="issue_book"),
    path("loans/", views.issue_list, name="issue_list"),
    path("staff/loans/<int:pk>/return/", views.issue_return, name="issue_return"),
    path("books/<int:book_pk>/reserve/", views.reservation_create, name="reservation_create"),
    path("fines/", views.fine_list, name="fine_list"),
    path("staff/fines/<int:pk>/update/", views.fine_update, name="fine_update"),
    path("staff/reports/", views.reports, name="reports"),
]
