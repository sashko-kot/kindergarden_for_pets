from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Accommodation(models.Model):
    PET_SPECIES_CHOICES = [
        ("all", "Любые питомцы"),
        ("cat", "Кошки"),
        ("dog", "Собаки"),
    ]

    title = models.CharField("название", max_length=120)
    description = models.TextField("описание")
    price_per_day = models.DecimalField("цена за сутки", max_digits=9, decimal_places=2)
    image_url = models.CharField("фотография", max_length=255)
    capacity = models.PositiveSmallIntegerField("вместимость", default=1)
    species = models.CharField("для кого", max_length=120, default="Кошки и небольшие собаки")
    allowed_pet_species = models.CharField(
        "разрешённый вид питомца",
        max_length=8,
        choices=PET_SPECIES_CHOICES,
        default="all",
    )
    is_available = models.BooleanField("доступно для бронирования", default=True)

    class Meta:
        ordering = ["price_per_day", "title"]
        verbose_name = "помещение"
        verbose_name_plural = "помещения"

    def __str__(self):
        return self.title

    @property
    def capacity_label(self):
        remainder_100 = self.capacity % 100
        remainder_10 = self.capacity % 10
        if 11 <= remainder_100 <= 14:
            noun = "гостей"
        elif remainder_10 == 1:
            noun = "гость"
        elif 2 <= remainder_10 <= 4:
            noun = "гостя"
        else:
            noun = "гостей"
        return f"{self.capacity} {noun}"


class Pet(models.Model):
    SPECIES_CHOICES = [
        ("cat", "Кошка"),
        ("dog", "Собака"),
        ("other", "Другой питомец"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pets",
        verbose_name="владелец",
    )
    name = models.CharField("кличка", max_length=80)
    species = models.CharField("вид", max_length=12, choices=SPECIES_CHOICES)
    age = models.PositiveSmallIntegerField(
        "возраст, лет",
        validators=[MinValueValidator(0), MaxValueValidator(40)],
    )
    notes = models.TextField("особенности и медицинские заметки", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "питомец"
        verbose_name_plural = "питомцы"

    def __str__(self):
        return self.name

    @property
    def age_label(self):
        remainder_100 = self.age % 100
        remainder_10 = self.age % 10
        if 11 <= remainder_100 <= 14:
            noun = "лет"
        elif remainder_10 == 1:
            noun = "год"
        elif 2 <= remainder_10 <= 4:
            noun = "года"
        else:
            noun = "лет"
        return f"{self.age} {noun}"


class ExtraService(models.Model):
    title = models.CharField("название", max_length=120)
    description = models.CharField("описание", max_length=240)
    price = models.DecimalField("цена", max_digits=9, decimal_places=2)
    is_veterinary = models.BooleanField("ветеринарная услуга", default=False)
    is_available = models.BooleanField("доступна", default=True)

    class Meta:
        ordering = ["is_veterinary", "price"]
        verbose_name = "дополнительная услуга"
        verbose_name_plural = "дополнительные услуги"

    def __str__(self):
        return self.title


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает оплаты"
        PAID = "paid", "Оплачено"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
        verbose_name="владелец",
    )
    pet = models.ForeignKey(Pet, on_delete=models.PROTECT, related_name="bookings", verbose_name="питомец")
    accommodation = models.ForeignKey(
        Accommodation,
        on_delete=models.PROTECT,
        related_name="bookings",
        verbose_name="помещение",
    )
    check_in = models.DateField("заезд")
    check_out = models.DateField("выезд")
    notes = models.TextField("комментарий", blank=True)
    nightly_rate = models.DecimalField("цена за сутки при бронировании", max_digits=9, decimal_places=2)
    total_price = models.DecimalField("итого", max_digits=10, decimal_places=2)
    status = models.CharField(
        "статус",
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField("создано", auto_now_add=True)
    services = models.ManyToManyField(ExtraService, through="BookingService", related_name="bookings")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "бронирование"
        verbose_name_plural = "бронирования"

    def __str__(self):
        return f"Бронирование №{self.pk} — {self.pet.name}"

    @property
    def nights(self):
        return (self.check_out - self.check_in).days


class BookingService(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="service_items")
    service = models.ForeignKey(ExtraService, on_delete=models.PROTECT, verbose_name="услуга")
    quantity = models.PositiveSmallIntegerField("количество", default=1)
    price_at_booking = models.DecimalField("цена на момент бронирования", max_digits=9, decimal_places=2)

    class Meta:
        verbose_name = "услуга в бронировании"
        verbose_name_plural = "услуги в бронировании"
        constraints = [
            models.UniqueConstraint(fields=["booking", "service"], name="unique_booking_service"),
        ]

    @property
    def line_total(self):
        return self.price_at_booking * self.quantity
