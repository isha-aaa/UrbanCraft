/* UrbanCart Interactive Enhancements */
document.addEventListener("DOMContentLoaded", () => {
  // Mobile navbar toggle
  const menuBtn = document.getElementById("mobileMenuBtn");
  const navLinks = document.getElementById("navLinks");
  if (menuBtn && navLinks) {
    menuBtn.addEventListener("click", () => {
      const isOpen = navLinks.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // Dismissible flash alerts
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alert = btn.closest(".alert");
      if (alert) alert.remove();
    });
  });

  // Auto-hide non-error alerts after 5 seconds
  document.querySelectorAll(".alert-success, .alert-info").forEach((alert) => {
    setTimeout(() => {
      alert.style.transition = "opacity 0.4s ease";
      alert.style.opacity = "0";
      setTimeout(() => alert.remove(), 400);
    }, 5000);
  });

  // Confirm destructive actions (delete buttons)
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("click", (event) => {
      const message = el.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  // Checkout payment method helper hint
  const paymentRadios = document.querySelectorAll('input[name="payment_method"]');
  const trxWrap = document.getElementById("trxRefWrap");
  if (paymentRadios.length && trxWrap) {
    const updateTrxVisibility = () => {
      const checked = document.querySelector('input[name="payment_method"]:checked');
      if (!checked) return;
      const isCod = checked.value === "Cash on Delivery";
      trxWrap.style.display = isCod ? "none" : "block";
    };
    paymentRadios.forEach((radio) => radio.addEventListener("change", updateTrxVisibility));
    updateTrxVisibility();
  }
});
