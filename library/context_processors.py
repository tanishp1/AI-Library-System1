def library_role(request):
    user = request.user
    staff = user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name__in=["Librarian", "Administrator"]).exists()
    )
    return {"library_staff": staff}
