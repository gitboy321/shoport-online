import json
from pathlib import Path
from django.core.management.base import BaseCommand
from store.models import Category, Product

class Command(BaseCommand):
    help = 'Add missing sample products; never overwrite existing products.'
    def handle(self, *args, **kwargs):
        root = Path(__file__).resolve().parents[2]
        data = json.loads((root / 'catalog.json').read_text(encoding='utf-8'))
        created = 0
        for row in data:
            category, _ = Category.objects.get_or_create(name=row['category'])
            if Product.objects.filter(category=category, name=row['name']).exists():
                continue
            product = Product(category=category, name=row['name'], description=row['description'],
                              price=row['price'], stock=20)
            filename = Path(row['image']).stem + '.png'
            if not (root / 'static' / 'store' / 'catalog' / filename).is_file():
                raise FileNotFoundError(filename)
            product.image.name = 'store/catalog/' + filename
            product.save()
            created += 1
        self.stdout.write(self.style.SUCCESS(f'Added {created} sample products; total products: {Product.objects.count()}'))
