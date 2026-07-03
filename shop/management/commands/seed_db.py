from django.core.management.base import BaseCommand
from shop.models import Product

class Command(BaseCommand):
    help = 'Seeds the database with premium mock products'

    def handle(self, *args, **options):
        self.stdout.write('Clearing existing products...')
        Product.objects.all().delete()

        products_data = [
            {
                'name': 'AURA Cyber Keyboard',
                'slug': 'cyber-keyboard',
                'description': 'A top-of-the-line mechanical keyboard featuring customizable hot-swappable switches, keycaps made from durable double-shot PBT, and multi-color programmable RGB backlighting. Fits perfectly into any high-end tech desk setup.',
                'price': 189.99,
                'stock': 15,
                'category': 'keyboards',
                'image_filename': 'cyber_keyboard.jpg'
            },
            {
                'name': 'AURA Studio Headset',
                'slug': 'studio-headphones',
                'description': 'Matte black over-ear monitoring headphones engineered for pristine studio sound resolution. Designed with plush memory foam ear cups covered in leather, an adjustable headband, and gold-plated connectors. Excellent acoustic isolation.',
                'price': 249.99,
                'stock': 20,
                'category': 'audio',
                'image_filename': 'studio_headphones.jpg'
            },
            {
                'name': 'AURA Walnut Desk Organizer',
                'slug': 'desk-organizer',
                'description': 'Sleek minimalist tray constructed from solid natural walnut wood and anodized aluminum space gray tray. Features custom slots for holding brass pens, a smartphone, paperclips, and keys. Keeps your writing and editing space clutter-free.',
                'price': 59.99,
                'stock': 8,
                'category': 'desk-accessories',
                'image_filename': 'desk_organizer.jpg'
            },
            {
                'name': 'AURA Monitor Smart Lightbar',
                'slug': 'monitor-lightbar',
                'description': 'An asymmetric LED light bar that mounts onto the top of your computer monitor. Emits glare-free light casting a warm or cool ambient glow over your keyboard. Features touch controls, auto-dimming brightness sensors, and USB-C power input.',
                'price': 89.99,
                'stock': 25,
                'category': 'lighting',
                'image_filename': 'monitor_lightbar.jpg'
            }
        ]

        self.stdout.write('Creating products...')
        for p_data in products_data:
            product = Product.objects.create(**p_data)
            self.stdout.write(f'Created product: {product.name}')

        self.stdout.write(self.style.SUCCESS('Successfully seeded database!'))
