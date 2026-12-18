from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Accommodation, Booking, ExtraService, Pet


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(label="Ваше имя", max_length=150)
    email = forms.EmailField(label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "username", "email")
        labels = {"username": "Логин"}


class PetForm(forms.ModelForm):
    class Meta:
        model = Pet
        fields = ("name", "species", "age", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class BookingForm(forms.ModelForm):
    services = forms.ModelMultipleChoiceField(
        label="Дополнительная забота",
        queryset=ExtraService.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = Booking
        fields = ("pet", "accommodation", "check_in", "check_out", "notes", "services")
        widgets = {
            "check_in": forms.DateInput(attrs={"type": "date"}),
            "check_out": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Питание, привычки или важные детали"}),
        }

    def __init__(self, *args, owner, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pet"].queryset = Pet.objects.filter(owner=owner)
        self.fields["accommodation"].queryset = Accommodation.objects.filter(is_available=True)
        self.fields["services"].queryset = ExtraService.objects.filter(is_available=True)
        self.fields["pet"].empty_label = "Выберите питомца"
        self.fields["accommodation"].empty_label = "Выберите комнату"

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get("check_in")
        check_out = cleaned_data.get("check_out")
        if check_in and check_in < timezone.localdate():
            self.add_error("check_in", "Дата заезда не может быть в прошлом.")
        if check_in and check_out and check_out <= check_in:
            self.add_error("check_out", "Выезд должен быть позже даты заезда.")
        pet = cleaned_data.get("pet")
        accommodation = cleaned_data.get("accommodation")
        if pet and accommodation and accommodation.allowed_pet_species not in ("all", pet.species):
            self.add_error("accommodation", "Эта комната предназначена для другого вида питомцев.")
        return cleaned_data
