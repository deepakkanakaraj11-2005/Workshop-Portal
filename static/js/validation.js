(function () {
  const ALLOWED_EXTS = [".jpg", ".jpeg", ".png", ".webp"];
  const MAX_BYTES = 2 * 1024 * 1024;

  function localTodayIso() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return y + "-" + m + "-" + d;
  }

  function setError(input, message) {
    clearError(input);
    if (!message) return;
    input.classList.add("is-invalid");
    const err = document.createElement("p");
    err.className = "field-error js-error";
    err.textContent = message;
    input.parentElement.appendChild(err);
  }

  function clearError(input) {
    input.classList.remove("is-invalid");
    const existing = input.parentElement.querySelectorAll(".js-error");
    existing.forEach(function (el) {
      el.remove();
    });
  }

  function checkImageInput(input) {
    clearError(input);
    if (!input.files || input.files.length === 0) return true;
    const file = input.files[0];
    const name = file.name.toLowerCase();
    const validExt = ALLOWED_EXTS.some(function (ext) {
      return name.endsWith(ext);
    });
    if (!validExt) {
      setError(input, "Please select a JPG, PNG, or WEBP image.");
      return false;
    }
    if (file.size > MAX_BYTES) {
      setError(input, "Image exceeds the 2 MB limit.");
      return false;
    }
    return true;
  }

  document.querySelectorAll('input[type="file"][name="avatar"]').forEach(function (input) {
    input.addEventListener("change", function () {
      checkImageInput(input);
    });
  });

  document.querySelectorAll("form[data-validate]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      let valid = true;
      const mode = form.getAttribute("data-validate");

      form.querySelectorAll("input, select, textarea").forEach(function (field) {
        clearError(field);
        if (field.hasAttribute("required") && field.type !== "file" && !field.value.trim()) {
          setError(field, "This field is required.");
          valid = false;
        }
        if (field.type === "email" && field.value.trim()) {
          const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(field.value.trim());
          if (!emailOk) {
            setError(field, "Enter a valid email address.");
            valid = false;
          }
        }
      });

      const avatarInput = form.querySelector('input[type="file"][name="avatar"]');
      if (avatarInput && !checkImageInput(avatarInput)) {
        valid = false;
      }

      if (mode === "workshop") {
        const seats = form.querySelector('[name="seat_limit"]');
        const duration = form.querySelector('[name="duration_hours"]');
        const dateField = form.querySelector('[name="session_date"]');
        const startField = form.querySelector('[name="start_time"]');
        const isEdit = form.getAttribute("data-is-edit") === "true";

        if (seats && Number(seats.value) < 1) {
          setError(seats, "Seat capacity must be at least 1.");
          valid = false;
        }
        if (duration && (Number(duration.value) < 0.5 || Number(duration.value) > 12)) {
          setError(duration, "Duration must be between 0.5 and 12 hours.");
          valid = false;
        }
        if (dateField && dateField.value && !isEdit) {
          if (dateField.value < localTodayIso()) {
            setError(dateField, "Session date cannot be in the past.");
            valid = false;
          }
        }
        if (startField && startField.value && duration && duration.value) {
          const parts = startField.value.split(":");
          const startMins = Number(parts[0]) * 60 + Number(parts[1]);
          const endMins = startMins + Number(duration.value) * 60;
          if (endMins > 24 * 60) {
            setError(duration, "Session end time cannot cross midnight.");
            valid = false;
          }
        }
      }

      if (mode === "proposal") {
        const seats = form.querySelector('[name="expected_seats"]');
        const duration = form.querySelector('[name="duration_hours"]');
        const dateField = form.querySelector('[name="preferred_date"]');
        const abstractField = form.querySelector('[name="abstract"]');

        if (seats && Number(seats.value) < 5) {
          setError(seats, "Expected seats must be at least 5.");
          valid = false;
        }
        if (duration && (Number(duration.value) < 0.5 || Number(duration.value) > 10)) {
          setError(duration, "Duration must be between 0.5 and 10 hours.");
          valid = false;
        }
        if (dateField && dateField.value) {
          if (dateField.value < localTodayIso()) {
            setError(dateField, "Preferred date must be today or later.");
            valid = false;
          }
        }
        if (abstractField && abstractField.value.trim().length < 20) {
          setError(abstractField, "Abstract must be at least 20 characters.");
          valid = false;
        }
      }

      if (!valid) {
        event.preventDefault();
      }
    });
  });
})();
