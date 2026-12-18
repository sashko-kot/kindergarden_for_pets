from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BookingForm, PetForm, RegistrationForm
from .models import Accommodation, Booking, BookingService, ExtraService, Pet
from .serializers import AccommodationSerializer, ExtraServiceSerializer


def home(request):
    rooms = Accommodation.objects.filter(is_available=True)
    return render(request, "shelter/home.html", {"rooms": rooms})


@api_view(["GET"])
def booking_catalog_api(request):
    rooms = Accommodation.objects.filter(is_available=True)
    services = ExtraService.objects.filter(is_available=True)
    return Response(
        {
            "rooms": AccommodationSerializer(rooms, many=True).data,
            "services": ExtraServiceSerializer(services, many=True).data,
        }
    )


@login_required
def create_booking(request):
    if not request.user.pets.exists():
        messages.info(request, "Сначала добавьте питомца — и мы подберём для него уютную комнату.")
        return redirect("pet_create")

    initial = {}
    if request.GET.get("room"):
        initial["accommodation"] = request.GET["room"]
    if request.GET.get("check_in"):
        initial["check_in"] = request.GET["check_in"]
    if request.GET.get("check_out"):
        initial["check_out"] = request.GET["check_out"]

    form = BookingForm(request.POST or None, owner=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            with transaction.atomic():
                room = Accommodation.objects.select_for_update().get(
                    pk=data["accommodation"].pk,
                    is_available=True,
                )
                overlaps = Booking.objects.filter(
                    accommodation=room,
                    status__in=[Booking.Status.PENDING, Booking.Status.PAID],
                    check_in__lt=data["check_out"],
                    check_out__gt=data["check_in"],
                )
                if overlaps.exists():
                    form.add_error("accommodation", "Эта комната уже занята на выбранные даты. Попробуйте другие.")
                else:
                    services = list(data["services"])
                    nights = (data["check_out"] - data["check_in"]).days
                    services_total = sum((service.price for service in services), Decimal("0.00"))
                    booking = form.save(commit=False)
                    booking.owner = request.user
                    booking.accommodation = room
                    booking.nightly_rate = room.price_per_day
                    booking.total_price = room.price_per_day * nights + services_total
                    booking.status = Booking.Status.PENDING
                    booking.save()
                    BookingService.objects.bulk_create(
                        [
                            BookingService(
                                booking=booking,
                                service=service,
                                quantity=1,
                                price_at_booking=service.price,
                            )
                            for service in services
                        ]
                    )
                    return redirect("booking_detail", pk=booking.pk)
        except Accommodation.DoesNotExist:
            form.add_error("accommodation", "Эта комната больше недоступна. Обновите страницу и выберите другую.")

    return render(request, "shelter/booking.html", {"form": form})


@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("pet", "accommodation").prefetch_related("service_items__service"),
        pk=pk,
        owner=request.user,
    )
    if request.method == "POST":
        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(pk=booking.pk, owner=request.user)
            if booking.status == Booking.Status.PENDING:
                booking.status = Booking.Status.PAID
                booking.save(update_fields=["status"])
                messages.success(request, "Оплата прошла — бронирование подтверждено. Будем ждать вас!")
        return redirect("booking_detail", pk=booking.pk)
    return render(request, "shelter/booking_detail.html", {"booking": booking})


@login_required
def account(request):
    pets = request.user.pets.all()
    bookings = request.user.bookings.select_related("pet", "accommodation").all()
    return render(request, "shelter/account.html", {"pets": pets, "bookings": bookings})


@login_required
def pet_create(request):
    form = PetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        pet = form.save(commit=False)
        pet.owner = request.user
        pet.save()
        messages.success(request, f"{pet.name} добавлен в вашу семью.")
        return redirect("account")
    return render(request, "shelter/pet_form.html", {"form": form, "heading": "Расскажите о питомце"})


@login_required
def pet_update(request, pk):
    pet = get_object_or_404(Pet, pk=pk, owner=request.user)
    form = PetForm(request.POST or None, instance=pet)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Карточка питомца обновлена.")
        return redirect("account")
    return render(request, "shelter/pet_form.html", {"form": form, "heading": f"Карточка: {pet.name}"})


def register(request):
    if request.user.is_authenticated:
        return redirect("account")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Добро пожаловать! Добавьте питомца, чтобы начать бронирование.")
        return redirect("pet_create")
    return render(request, "registration/register.html", {"form": form})
