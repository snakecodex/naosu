/* =====================================
   NAOSU - APPLICATION
===================================== */

const STORAGE_KEY = "naosu_reports";
const THEME_KEY = "naosu_theme";

// =====================================
// ELEMENTY DOM
// =====================================

const reportForm = document.getElementById("report-form");
const reportsList = document.getElementById("reports-list");

const employeeIdGroup = document.getElementById("employee-id-group");
const employeeIdInput = document.getElementById("employee-id");

const photoInput = document.getElementById("photo");
const fileName = document.getElementById("file-name");

const searchInput = document.getElementById("search-input");
const statusFilter = document.getElementById("status-filter");
const priorityFilter = document.getElementById("priority-filter");

const emptyState = document.getElementById("empty-state");

const modal = document.getElementById("details-modal");
const modalTitle = document.getElementById("modal-title");
const modalContent = document.getElementById("modal-content");
const modalStatus = document.getElementById("modal-status");

const themeToggle = document.getElementById("theme-toggle");

let selectedReportId = null;

// =====================================
// POBIERANIE ZGŁOSZEŃ
// =====================================

function getReports() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
  } catch (error) {
    console.error("Nie udało się odczytać zgłoszeń:", error);
    return [];
  }
}

// =====================================
// ZAPISYWANIE ZGŁOSZEŃ
// =====================================

function saveReports(reports) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(reports));
    return true;
  } catch (error) {
    alert(
      "Nie udało się zapisać zgłoszenia. " +
        "Pamięć przeglądarki może być pełna. " +
        "Spróbuj usunąć zdjęcie lub zmniejszyć jego rozmiar."
    );

    console.error(error);
    return false;
  }
}

// =====================================
// POMOCNICZE
// =====================================

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => {
    const entities = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#039;",
    };

    return entities[character];
  });
}

function formatDate(date) {
  return new Date(date).toLocaleDateString("pl-PL", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

function getNextId(reports) {
  const maxId = reports.reduce((max, report) => {
    const number = Number(report.id.split("-")[1]) || 0;

    return Math.max(max, number);
  }, 0);

  return `NAO-${String(maxId + 1).padStart(4, "0")}`;
}

// =====================================
// NAZWY PRIORYTETÓW
// =====================================

function getPriorityName(priority) {
  const priorities = {
    low: "Niska",
    medium: "Średnia",
    high: "Wysoka",
    critical: "Krytyczna",
  };

  return priorities[priority] || priority;
}

function getStatusName(status) {
  const statuses = {
    new: "Nowe",
    progress: "W trakcie",
    waiting: "Oczekujące",
    done: "Zakończone",
  };

  return statuses[status] || status;
}

// =====================================
// WYBÓR GOŚĆ / PRACOWNIK
// =====================================

document.querySelectorAll('input[name="user-type"]').forEach((input) => {
  input.addEventListener("change", () => {
    const isEmployee =
      document.querySelector('input[name="user-type"]:checked').value ===
      "employee";

    // Pokazywanie / ukrywanie pola
    employeeIdGroup.hidden = !isEmployee;

    // Identyfikator wymagany tylko dla pracownika
    employeeIdInput.required = isEmployee;

    // Czyszczenie identyfikatora po przełączeniu na gościa
    if (!isEmployee) {
      employeeIdInput.value = "";
    }

    // Aktualizacja wyglądu przycisków
    document.querySelectorAll(".user-type-option").forEach((option) => {
      option.classList.toggle("active", option.querySelector("input").checked);
    });
  });
});

// =====================================
// WYBÓR ZDJĘCIA
// =====================================

photoInput.addEventListener("change", () => {
  const file = photoInput.files[0];

  if (!file) {
    fileName.textContent = "PNG, JPG lub WEBP";
    return;
  }

  const allowedTypes = ["image/png", "image/jpeg", "image/webp"];

  if (!allowedTypes.includes(file.type)) {
    alert("Wybierz plik PNG, JPG lub WEBP.");

    photoInput.value = "";
    fileName.textContent = "PNG, JPG lub WEBP";

    return;
  }

  if (file.size > 2 * 1024 * 1024) {
    alert("Maksymalny rozmiar zdjęcia to 2 MB.");

    photoInput.value = "";
    fileName.textContent = "PNG, JPG lub WEBP";

    return;
  }

  fileName.textContent = file.name;
});

// =====================================
// ODCZYT ZDJĘCIA
// =====================================

function readPhoto(file) {
  return new Promise((resolve, reject) => {
    if (!file) {
      resolve(null);
      return;
    }

    const reader = new FileReader();

    reader.onload = () => resolve(reader.result);

    reader.onerror = () => reject(new Error("Nie udało się odczytać zdjęcia."));

    reader.readAsDataURL(file);
  });
}

// =====================================
// WYSYŁANIE FORMULARZA
// =====================================

reportForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const submitButton = reportForm.querySelector('button[type="submit"]');

  submitButton.disabled = true;

  const originalText = submitButton.innerHTML;

  submitButton.textContent = "Zapisywanie...";

  try {
    const formData = new FormData(reportForm);

    const photo = await readPhoto(photoInput.files[0]);

    const reports = getReports();

    const newReport = {
      id: getNextId(reports),

      userType: formData.get("user-type"),

      employeeId: formData.get("employee-id") || "",

      title: formData.get("title").trim(),

      location: formData.get("location").trim(),

      category: formData.get("category"),

      description: formData.get("description").trim(),

      priority: formData.get("priority"),

      reporter: formData.get("reporter").trim(),

      photo: photo,

      status: "new",

      createdAt: new Date().toISOString(),
    };

    reports.unshift(newReport);

    if (!saveReports(reports)) {
      return;
    }

    reportForm.reset();

    employeeIdGroup.hidden = true;
    employeeIdInput.required = false;

    fileName.textContent = "PNG, JPG lub WEBP";

    document.querySelectorAll(".user-type-option").forEach((option) => {
      option.classList.toggle("active", option.querySelector("input").checked);
    });

    renderReports();

    alert(`Zgłoszenie ${newReport.id} zostało dodane!`);

    document.getElementById("reports-count").scrollIntoView({
      behavior: "smooth",
      block: "center",
    });
  } catch (error) {
    alert("Wystąpił błąd podczas dodawania zgłoszenia.");

    console.error(error);
  } finally {
    submitButton.disabled = false;
    submitButton.innerHTML = originalText;
  }
});

// =====================================
// RENDEROWANIE TABELI
// =====================================

function renderReports() {
  const reports = getReports();

  const searchValue = searchInput.value.toLowerCase().trim();

  const selectedStatus = statusFilter.value;

  const selectedPriority = priorityFilter.value;

  const filteredReports = reports.filter((report) => {
    const searchableText = [
      report.id,
      report.title,
      report.location,
      report.reporter,
      report.description,
      report.category,
    ]
      .join(" ")
      .toLowerCase();

    const matchesSearch = searchableText.includes(searchValue);

    const matchesStatus =
      selectedStatus === "all" || report.status === selectedStatus;

    const matchesPriority =
      selectedPriority === "all" || report.priority === selectedPriority;

    return matchesSearch && matchesStatus && matchesPriority;
  });

  // Czyścimy tabelę

  reportsList.innerHTML = "";

  // Generujemy wiersze

  filteredReports.forEach((report) => {
    const row = document.createElement("tr");

    row.innerHTML = `

            <td>
                <span class="report-id">
                    ${escapeHTML(report.id)}
                </span>
            </td>

            <td>
                <span class="report-title">
                    ${escapeHTML(report.title)}
                </span>

                <span class="report-category">
                    ${escapeHTML(report.category)}
                </span>
            </td>

            <td>
                ${escapeHTML(report.location)}
            </td>

            <td>
                ${escapeHTML(report.reporter)}
            </td>

            <td>
                <span class="report-date">
                    ${formatDate(report.createdAt)}
                </span>
            </td>

            <td>
                <span class="priority priority-${escapeHTML(report.priority)}">
                    ${escapeHTML(getPriorityName(report.priority))}
                </span>
            </td>

            <td>
                <span class="status status-${escapeHTML(report.status)}">
                    ${escapeHTML(getStatusName(report.status))}
                </span>
            </td>

            <td>
                <button
                    class="details-button"
                    data-id="${escapeHTML(report.id)}"
                >
                    Szczegóły →
                </button>
            </td>

        `;

    reportsList.appendChild(row);
  });

  // Pusty stan

  emptyState.hidden = filteredReports.length !== 0;

  // Liczniki

  updateStatistics(reports);
}

// =====================================
// STATYSTYKI
// =====================================

function updateStatistics(reports) {
  document.getElementById("reports-count").textContent = reports.length;

  document.getElementById("stat-all").textContent = reports.length;

  document.getElementById("stat-new").textContent = reports.filter(
    (report) => report.status === "new"
  ).length;

  document.getElementById("stat-progress").textContent = reports.filter(
    (report) => report.status === "progress"
  ).length;

  document.getElementById("stat-done").textContent = reports.filter(
    (report) => report.status === "done"
  ).length;
}

// =====================================
// WYSZUKIWANIE I FILTROWANIE
// =====================================

searchInput.addEventListener("input", renderReports);

statusFilter.addEventListener("change", renderReports);

priorityFilter.addEventListener("change", renderReports);

// =====================================
// OTWIERANIE SZCZEGÓŁÓW
// =====================================

reportsList.addEventListener("click", (event) => {
  const button = event.target.closest(".details-button");

  if (!button) return;

  openReportDetails(button.dataset.id);
});

function openReportDetails(id) {
  const reports = getReports();

  const report = reports.find((item) => item.id === id);

  if (!report) return;

  selectedReportId = id;

  modalTitle.textContent = report.id;

  modalStatus.value = report.status;

  modalContent.innerHTML = `

        <div class="modal-field">
            <small>TYTUŁ ZGŁOSZENIA</small>
            <p>${escapeHTML(report.title)}</p>
        </div>

        <div class="modal-field">
            <small>LOKALIZACJA</small>
            <p>${escapeHTML(report.location)}</p>
        </div>

        <div class="modal-field">
            <small>KATEGORIA</small>
            <p>${escapeHTML(report.category)}</p>
        </div>

        <div class="modal-field">
            <small>OPIS USTERKI</small>
            <p>${escapeHTML(report.description).replace(/\n/g, "<br>")}</p>
        </div>

        <div class="modal-field">
            <small>OSOBA ZGŁASZAJĄCA</small>
            <p>${escapeHTML(report.reporter)}</p>
        </div>

        <div class="modal-field">
            <small>RODZAJ UŻYTKOWNIKA</small>
            <p>
                ${report.userType === "employee" ? "Pracownik" : "Gość"}
            </p>
        </div>

        ${
          report.employeeId
            ? `
            <div class="modal-field">
                <small>IDENTYFIKATOR PRACOWNIKA</small>
                <p>${escapeHTML(report.employeeId)}</p>
            </div>
        `
            : ""
        }

        <div class="modal-field">
            <small>DATA ZGŁOSZENIA</small>
            <p>${formatDate(report.createdAt)}</p>
        </div>

        <div class="modal-field">
            <small>PILNOŚĆ</small>
            <p>${escapeHTML(getPriorityName(report.priority))}</p>
        </div>

        ${
          report.photo
            ? `
            <div class="modal-field">
                <small>ZAŁĄCZONE ZDJĘCIE</small>
                <img
                    src="${report.photo}"
                    class="modal-photo"
                    alt="Zdjęcie zgłoszonej usterki"
                >
            </div>
        `
            : ""
        }

    `;

  modal.classList.add("active");
}

// =====================================
// ZAMYKANIE MODALA
// =====================================

document.getElementById("modal-close").addEventListener("click", () => {
  modal.classList.remove("active");
});

modal.addEventListener("click", (event) => {
  if (event.target === modal) {
    modal.classList.remove("active");
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    modal.classList.remove("active");
  }
});

// =====================================
// ZMIANA STATUSU
// =====================================

document.getElementById("save-status").addEventListener("click", () => {
  if (!selectedReportId) return;

  const reports = getReports();

  const report = reports.find((item) => item.id === selectedReportId);

  if (!report) return;

  report.status = modalStatus.value;

  if (!saveReports(reports)) return;

  renderReports();

  modal.classList.remove("active");
});

// =====================================
// MOTYW JASNY / CIEMNY
// =====================================

function applyTheme(theme) {
  document.body.classList.toggle("light-theme", theme === "light");

  themeToggle.innerHTML =
    theme === "light"
      ? "☾ <span>Tryb ciemny</span>"
      : "☼ <span>Tryb jasny</span>";
}

const savedTheme = localStorage.getItem(THEME_KEY) || "dark";

applyTheme(savedTheme);

themeToggle.addEventListener("click", () => {
  const isLight = document.body.classList.contains("light-theme");

  const newTheme = isLight ? "dark" : "light";

  localStorage.setItem(THEME_KEY, newTheme);

  applyTheme(newTheme);
});

// =====================================
// START APLIKACJI
// =====================================

renderReports();
// =====================================
// USUWANIE WSZYSTKICH ZGŁOSZEŃ
// =====================================

document.getElementById("clear-reports").addEventListener("click", () => {
  const reports = getReports();

  if (reports.length === 0) {
    alert("Tabela zgłoszeń jest już pusta.");
    return;
  }

  const confirmed = confirm(
    `Czy na pewno chcesz usunąć wszystkie ${reports.length} zgłoszenia?\n\nTej operacji nie można cofnąć.`
  );

  if (!confirmed) return;

  localStorage.removeItem(STORAGE_KEY);

  renderReports();

  alert("Wszystkie zgłoszenia zostały usunięte.");
});
