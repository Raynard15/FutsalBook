// Interaksi ringan untuk formulir booking.
document.documentElement.classList.add("js-ready");

const courtSelect = document.querySelector("#court_id");
const durationInput = document.querySelector("#duration_hours");
const estimatedPrice = document.querySelector("#estimated_price");

function updatePriceEstimate() {
  if (!courtSelect || !durationInput || !estimatedPrice) return;

  const selectedCourt = courtSelect.options[courtSelect.selectedIndex];
  const hourlyRate = Number(selectedCourt?.dataset.rate || 0);
  const duration = Number(durationInput.value || 0);
  const formatter = new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  });
  estimatedPrice.textContent = formatter.format(hourlyRate * duration);
}

courtSelect?.addEventListener("change", updatePriceEstimate);
durationInput?.addEventListener("input", updatePriceEstimate);
updatePriceEstimate();
