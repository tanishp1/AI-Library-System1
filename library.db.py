import os

import django


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()

    from library.models import Book

    for book in Book.objects.values_list("title", "author", "available_copies"):
        print(book)


if __name__ == "__main__":
    main()
