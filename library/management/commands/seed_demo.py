from django.core.management.base import BaseCommand

from library.models import Book, Category


SAMPLE_BOOKS = [
    ("A Map of Quiet Places", "Mira Ellery", "Literary fiction", 4),
    ("The Glass Orchard", "Rowan Vale", "Literary fiction", 2),
    ("Small Worlds, Wide Skies", "Nadia Sol", "Science", 3),
    ("A Brief Atlas of Tomorrow", "Elliot Maren", "Science", 2),
    ("The Clockmaker's Garden", "Lena Wren", "Fantasy", 3),
    ("River of Paper", "Arun Bell", "Fantasy", 2),
    ("Notes from the Blue Room", "Sana Hart", "Poetry", 2),
    ("The Everyday Experiment", "Theo Finch", "History", 3),
]


class Command(BaseCommand):
    help = "Add a small sample catalogue for a first-run demonstration."

    def handle(self, *args, **options):
        created = 0
        for title, author, category_name, copies in SAMPLE_BOOKS:
            category, _ = Category.objects.get_or_create(name=category_name)
            _, was_created = Book.objects.get_or_create(
                title=title,
                author=author,
                defaults={
                    "category": category,
                    "total_copies": copies,
                    "available_copies": copies,
                },
            )
            created += int(was_created)
        self.stdout.write(self.style.SUCCESS(f"Sample catalogue ready ({created} new books added)."))
