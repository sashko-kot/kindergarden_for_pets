document.addEventListener("DOMContentLoaded", function () {
  var menuButton = document.querySelector(".menu-toggle");
  var navigation = document.querySelector(".main-nav");
  if (menuButton && navigation) {
    menuButton.addEventListener("click", function () {
      var isOpen = navigation.classList.toggle("is-open");
      menuButton.setAttribute("aria-expanded", String(isOpen));
    });
  }

  var roomField = document.getElementById("id_accommodation");
  var checkInField = document.getElementById("id_check_in");
  var checkOutField = document.getElementById("id_check_out");
  var serviceFields = document.querySelectorAll('input[name="services"]');
  var roomPrice = document.querySelector("[data-room-price]");
  var nightCount = document.querySelector("[data-night-count]");
  var serviceTotal = document.querySelector("[data-service-total]");
  var total = document.querySelector("[data-total]");
  var calculationError = document.querySelector("[data-calculation-error]");
  if (!roomField || !checkInField || !checkOutField || !roomPrice || !nightCount || !serviceTotal || !total) return;

  var bookingData = null;
  var rubles = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 });

  function updateSummary() {
    if (!bookingData) return;
    var room = bookingData.rooms.find(function (item) { return String(item.id) === roomField.value; });
    var rate = room ? Number(room.price_per_day) : 0;
    var nights = 0;
    if (checkInField.value && checkOutField.value) {
      var start = new Date(checkInField.value + "T00:00:00");
      var end = new Date(checkOutField.value + "T00:00:00");
      nights = Math.max(0, Math.round((end - start) / 86400000));
    }
    var extras = 0;
    serviceFields.forEach(function (field) {
      if (field.checked) {
        var service = bookingData.services.find(function (item) { return String(item.id) === field.value; });
        if (service) extras += Number(service.price);
      }
    });
    roomPrice.textContent = rate ? rubles.format(rate) + " ₽ / сутки" : "—";
    nightCount.textContent = nights ? nights + (nights === 1 ? " ночь" : " ноч." ) : "—";
    serviceTotal.textContent = extras ? rubles.format(extras) + " ₽" : "0 ₽";
    total.textContent = nights && rate ? rubles.format(rate * nights + extras) + " ₽" : "—";
  }

  [roomField, checkInField, checkOutField].forEach(function (field) {
    if (field) field.addEventListener("change", updateSummary);
  });
  serviceFields.forEach(function (field) { field.addEventListener("change", updateSummary); });
  fetch("/api/v1/catalog/", { headers: { Accept: "application/json" } })
    .then(function (response) {
      if (!response.ok) throw new Error("Catalog request failed with status " + response.status);
      return response.json();
    })
    .then(function (catalog) {
      bookingData = catalog;
      updateSummary();
    })
    .catch(function (error) {
      calculationError.hidden = false;
      console.error("Could not load booking prices.", error);
    });
});
