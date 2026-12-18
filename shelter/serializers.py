from rest_framework import serializers

from .models import Accommodation, ExtraService


class AccommodationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Accommodation
        fields = (
            "id",
            "title",
            "description",
            "price_per_day",
            "image_url",
            "capacity",
            "species",
            "allowed_pet_species",
        )


class ExtraServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExtraService
        fields = ("id", "title", "description", "price", "is_veterinary")
