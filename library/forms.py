from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import Book, Category, MemberProfile

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField()
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    phone = forms.CharField(max_length=30, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        if commit:
            with transaction.atomic():
                user.save()
                MemberProfile.objects.create(
                    user=user, phone=self.cleaned_data.get("phone", "").strip()
                )
        return user


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ("title", "author", "isbn", "category", "total_copies", "description")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.borrowed_copies = (
            self.instance.total_copies - self.instance.available_copies
            if self.instance.pk
            else 0
        )

    def clean_isbn(self):
        return (self.cleaned_data["isbn"] or "").strip() or None

    def clean_total_copies(self):
        total = self.cleaned_data["total_copies"]
        if self.instance.pk:
            if total < self.borrowed_copies:
                raise forms.ValidationError(
                    f"{self.borrowed_copies} copies are currently on loan; total copies cannot be lower."
                )
        return total

    def save(self, commit=True):
        book = super().save(commit=False)
        if self.instance.pk:
            book.available_copies = book.total_copies - self.borrowed_copies
        else:
            book.available_copies = book.total_copies
        if commit:
            book.save()
            self.save_m2m()
        return book


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }


class MemberForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    class Meta:
        model = MemberProfile
        fields = ("phone", "address", "status", "preferred_categories")
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "preferred_categories": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["first_name"].initial = self.instance.user.first_name
            self.fields["last_name"].initial = self.instance.user.last_name
            self.fields["email"].initial = self.instance.user.email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        user_id = self.instance.user_id if self.instance.pk else None
        if User.objects.filter(email__iexact=email).exclude(pk=user_id).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.user.first_name = self.cleaned_data["first_name"].strip()
        profile.user.last_name = self.cleaned_data["last_name"].strip()
        profile.user.email = self.cleaned_data["email"]
        if commit:
            profile.user.save()
            profile.save()
            self.save_m2m()
        return profile


class IssueForm(forms.Form):
    book = forms.ModelChoiceField(queryset=Book.objects.none(), label="Book")
    member = forms.ModelChoiceField(
        queryset=MemberProfile.objects.none(), label="Member"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["book"].queryset = Book.objects.order_by("title")
        self.fields["member"].queryset = MemberProfile.objects.filter(
            status=MemberProfile.Status.ACTIVE, user__is_active=True
        ).select_related("user")
