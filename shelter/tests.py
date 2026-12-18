from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Accommodation, Booking, ExtraService, Pet


class BookingFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="good-test-password")
        self.pet = Pet.objects.create(
            owner=self.owner,
            name="Мята",
            species="cat",
            age=3,
        )
        self.room = Accommodation.objects.create(
            title="Солнечная комната",
            description="Тихая светлая комната.",
            price_per_day=Decimal("1800.00"),
            image_url="https://example.com/room.jpg",
        )
        self.service = ExtraService.objects.create(
            title="Ветосмотр",
            description="Осмотр специалиста.",
            price=Decimal("500.00"),
            is_veterinary=True,
        )
        self.check_in = timezone.localdate() + timedelta(days=4)
        self.check_out = self.check_in + timedelta(days=3)

    def test_booking_saves_server_calculated_total_and_price_snapshot(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            "/booking/",
            {
                "pet": self.pet.pk,
                "accommodation": self.room.pk,
                "check_in": self.check_in.isoformat(),
                "check_out": self.check_out.isoformat(),
                "services": [self.service.pk],
                "notes": "Привычный корм в сумке.",
            },
        )

        booking = Booking.objects.get()
        self.assertRedirects(response, f"/booking/{booking.pk}/")
        self.assertEqual(booking.total_price, Decimal("5900.00"))
        self.assertEqual(booking.nightly_rate, Decimal("1800.00"))
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertEqual(booking.service_items.get().price_at_booking, Decimal("500.00"))

    def test_overlapping_booking_is_rejected(self):
        Booking.objects.create(
            owner=self.owner,
            pet=self.pet,
            accommodation=self.room,
            check_in=self.check_in,
            check_out=self.check_out,
            nightly_rate=self.room.price_per_day,
            total_price=Decimal("5400.00"),
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            "/booking/",
            {
                "pet": self.pet.pk,
                "accommodation": self.room.pk,
                "check_in": self.check_in.isoformat(),
                "check_out": (self.check_out + timedelta(days=1)).isoformat(),
                "services": [],
                "notes": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Booking.objects.count(), 1)
        self.assertContains(response, "уже занята")

    def test_room_type_must_match_pet_species(self):
        self.room.allowed_pet_species = "dog"
        self.room.save(update_fields=["allowed_pet_species"])
        self.client.force_login(self.owner)

        response = self.client.post(
            "/booking/",
            {
                "pet": self.pet.pk,
                "accommodation": self.room.pk,
                "check_in": self.check_in.isoformat(),
                "check_out": self.check_out.isoformat(),
                "services": [],
                "notes": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Booking.objects.exists())
        self.assertContains(response, "предназначена для другого вида")

    def test_booking_cannot_use_another_users_pet(self):
        stranger = User.objects.create_user(username="stranger", password="good-test-password")
        other_pet = Pet.objects.create(
            owner=stranger,
            name="Чужой питомец",
            species="cat",
            age=2,
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            "/booking/",
            {
                "pet": other_pet.pk,
                "accommodation": self.room.pk,
                "check_in": self.check_in.isoformat(),
                "check_out": self.check_out.isoformat(),
                "services": [],
                "notes": "",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Booking.objects.exists())

    def test_checkout_day_can_be_used_for_next_booking(self):
        Booking.objects.create(
            owner=self.owner,
            pet=self.pet,
            accommodation=self.room,
            check_in=self.check_in,
            check_out=self.check_out,
            nightly_rate=self.room.price_per_day,
            total_price=Decimal("5400.00"),
        )
        second_pet = Pet.objects.create(
            owner=self.owner,
            name="Сосед",
            species="cat",
            age=2,
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            "/booking/",
            {
                "pet": second_pet.pk,
                "accommodation": self.room.pk,
                "check_in": self.check_out.isoformat(),
                "check_out": (self.check_out + timedelta(days=2)).isoformat(),
                "services": [],
                "notes": "",
            },
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.count(), 2)

    def test_user_cannot_view_another_owners_booking(self):
        booking = Booking.objects.create(
            owner=self.owner,
            pet=self.pet,
            accommodation=self.room,
            check_in=self.check_in,
            check_out=self.check_out,
            nightly_rate=self.room.price_per_day,
            total_price=Decimal("5400.00"),
        )
        stranger = User.objects.create_user(username="stranger", password="good-test-password")
        self.client.force_login(stranger)

        response = self.client.get(f"/booking/{booking.pk}/")

        self.assertEqual(response.status_code, 404)

    def test_payment_confirms_booking(self):
        booking = Booking.objects.create(
            owner=self.owner,
            pet=self.pet,
            accommodation=self.room,
            check_in=self.check_in,
            check_out=self.check_out,
            nightly_rate=self.room.price_per_day,
            total_price=Decimal("5400.00"),
        )
        self.client.force_login(self.owner)

        response = self.client.post(f"/booking/{booking.pk}/")

        self.assertRedirects(response, f"/booking/{booking.pk}/")
        booking.refresh_from_db()
        self.assertEqual(booking.status, Booking.Status.PAID)


class PublicPagesTests(TestCase):
    def test_homepage_renders_room_catalog(self):
        room = Accommodation.objects.create(
            title="Комната с садом",
            description="Зелёный двор.",
            price_per_day=Decimal("2400.00"),
            image_url="https://example.com/garden.jpg",
        )

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, room.title)
        self.assertContains(response, room.image_url)

    def test_booking_catalog_api_returns_room_and_service_prices(self):
        room = Accommodation.objects.create(
            title="Api room",
            description="Room details.",
            price_per_day=Decimal("2100.00"),
            image_url="https://example.com/api-room.jpg",
        )
        service = ExtraService.objects.create(
            title="Api service",
            description="Service details.",
            price=Decimal("350.00"),
        )

        response = self.client.get("/api/v1/catalog/")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["rooms"][0]["id"], room.pk)
        self.assertEqual(payload["rooms"][0]["price_per_day"], "2100.00")
        self.assertEqual(payload["services"][0]["id"], service.pk)
        self.assertEqual(payload["services"][0]["price"], "350.00")
