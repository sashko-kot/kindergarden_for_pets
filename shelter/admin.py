from django.contrib import admin

from .models import Accommodation, Booking, BookingService, ExtraService, Pet


@admin.register(Accommodation)
class AccommodationAdmin(admin.ModelAdmin):
    list_display = ("title", "price_per_day", "capacity", "is_available")
    list_filter = ("is_available",)
    search_fields = ("title", "description")


@admin.register(Pet)
class PetAdmin(admin.ModelAdmin):
    list_display = ("name", "species", "owner", "age")
    list_filter = ("species",)
    search_fields = ("name", "owner__username")


@admin.register(ExtraService)
class ExtraServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "price", "is_veterinary", "is_available")
    list_filter = ("is_veterinary", "is_available")


class BookingServiceInline(admin.TabularInline):
    model = BookingService
    extra = 0
    readonly_fields = ("price_at_booking",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "owner", "pet", "accommodation", "check_in", "check_out", "total_price", "status")
    list_filter = ("status", "accommodation")
    search_fields = ("owner__username", "pet__name")
    inlines = (BookingServiceInline,)
