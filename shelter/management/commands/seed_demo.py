from django.core.management.base import BaseCommand

from shelter.models import Accommodation, ExtraService


ROOMS = [
    {
        "title": "Светлая мансарда",
        "description": "Солнечное пространство с мягким лежаком, укромным уголком и видом на сад.",
        "price_per_day": "1800.00",
        "image_url": "/static/images/room-attic.jpg",
        "capacity": 1,
        "species": "Кошки и собаки",
        "allowed_pet_species": "all",
    },
    {
        "title": "Комната с садом",
        "description": "Тихая комната с собственным выходом во двор для прогулок и игр.",
        "price_per_day": "2400.00",
        "image_url": "/static/images/room-garden.jpg",
        "capacity": 2,
        "species": "Кошки и собаки",
        "allowed_pet_species": "all",
    },
    {
        "title": "Тихое гнёздышко",
        "description": "Камерная комната в спокойной зоне — для тех, кто ценит тишину.",
        "price_per_day": "1500.00",
        "image_url": "/static/images/room-nest.jpg",
        "capacity": 1,
        "species": "Кошки",
        "allowed_pet_species": "cat",
    },
]

SERVICES = [
    {
        "title": "Две дополнительные прогулки",
        "description": "Ещё больше свежего воздуха и новых запахов.",
        "price": "450.00",
        "is_veterinary": False,
    },
    {
        "title": "Индивидуальный рацион",
        "description": "Приготовим и подадим еду по вашим инструкциям.",
        "price": "300.00",
        "is_veterinary": False,
    },
    {
        "title": "Ветеринарный осмотр",
        "description": "Плановая проверка самочувствия специалистом.",
        "price": "1200.00",
        "is_veterinary": True,
    },
    {
        "title": "Приём лекарств по расписанию",
        "description": "Аккуратно дадим назначенные вами препараты.",
        "price": "250.00",
        "is_veterinary": True,
    },
]


class Command(BaseCommand):
    help = "Добавить демонстрационные комнаты и услуги"

    def handle(self, *args, **options):
        created_rooms = 0
        for room in ROOMS:
            _, created = Accommodation.objects.update_or_create(
                title=room["title"],
                defaults=room,
            )
            created_rooms += int(created)

        created_services = 0
        for service in SERVICES:
            _, created = ExtraService.objects.update_or_create(
                title=service["title"],
                defaults=service,
            )
            created_services += int(created)

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово: добавлено комнат — {created_rooms}, услуг — {created_services}."
            )
        )
