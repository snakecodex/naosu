// Wywołania API Naosu w jednym miejscu. Kontrakt: docs/api.md.
//
// USE_MOCK = true: atrapa w przeglądarce z danymi z przykładów kontraktu, bez adresów API.
// Po scaleniu SF-04 do SF-06 zmieniamy na false i te same funkcje wołają serwer.
export const USE_MOCK = true;

// Polskie etykiety kodów z kontraktu (słowniki).
export const LABELS = {
  category: {
    electrical: "Elektryka",
    plumbing: "Hydraulika",
    heating_cooling: "Ogrzewanie i klimatyzacja",
    appliances: "Urządzenia",
    furniture: "Meble i wyposażenie",
    it_network: "IT i sieć",
    other: "Inne",
  },
  priority: { low: "Niski", medium: "Średni", high: "Wysoki" },
  status: { new: "Nowe", suggested: "Czeka na decyzję", classified: "Sklasyfikowane" },
  decision: { approve: "Zatwierdzone", correct: "Poprawione" },
  field: {
    title: "Tytuł",
    description: "Opis",
    location: "Miejsce",
    category: "Kategoria",
    priority: "Priorytet",
  },
};

// Błąd API z komunikatem do pokazania użytkownikowi.
export class ApiError extends Error {
  constructor(status, message, fields = []) {
    super(message);
    this.status = status; // kod HTTP: 404, 409, 422 albo inny
    this.fields = fields; // przy 422: nazwy pól z błędem, np. ["title"]
  }
}

// Wspólna obsługa błędów: przy 404 i 409 detail jest tekstem, przy 422 listą.
export function toApiError(status, data) {
  const detail = data ? data.detail : undefined;
  if (Array.isArray(detail)) {
    const fields = detail.map((item) => (item.loc || []).at(-1)).filter(Boolean);
    const labels = [...new Set(fields.map((field) => LABELS.field[field] || field))];
    return new ApiError(status, `Popraw pole: ${labels.join(", ")}`, fields);
  }
  if (typeof detail === "string") {
    return new ApiError(status, detail);
  }
  return new ApiError(status, "Coś poszło nie tak. Spróbuj ponownie.");
}

async function request(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw toApiError(response.status, data);
  }
  return data;
}

// 1. POST /tickets
export function createTicket({ title, description, location }) {
  if (USE_MOCK) return mock.createTicket({ title, description, location });
  return request("POST", "/tickets", { title, description, location });
}

// 2. GET /tickets, opcjonalnie ?status=new|suggested|classified
export function listTickets(status) {
  if (USE_MOCK) return mock.listTickets(status);
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return request("GET", `/tickets${query}`);
}

// 3. GET /tickets/{id}
export function getTicket(id) {
  if (USE_MOCK) return mock.getTicket(id);
  return request("GET", `/tickets/${encodeURIComponent(id)}`);
}

// 4. POST /tickets/{id}/suggest
export function requestSuggestion(id) {
  if (USE_MOCK) return mock.requestSuggestion(id);
  return request("POST", `/tickets/${encodeURIComponent(id)}/suggest`);
}

// 5. POST /tickets/{id}/decision, np. { decision: "approve" }
//    albo { decision: "correct", category: "plumbing", priority: "high" }
export function decide(id, decision) {
  if (USE_MOCK) return mock.decide(id, decision);
  return request("POST", `/tickets/${encodeURIComponent(id)}/decision`, decision);
}

// Atrapa: zachowuje się jak kontrakt (statusy, komunikaty 404, 409 i 422).
const mock = (() => {
  const NOT_FOUND = "Nie ma takiego zgłoszenia.";
  const NO_SUGGESTION = "Najpierw poproś AI o propozycję.";
  const ALREADY_DECIDED = "Decyzja w tym zgłoszeniu już zapadła.";
  const LIMITS = { title: 120, description: 2000, location: 120 };
  const now = () => new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const copy = (value) => structuredClone(value);
  const tickets = [
    {
      id: 1,
      title: "Cieknie kran",
      description: "W łazience kapie woda z kranu.",
      location: "Pokój 204",
      status: "suggested",
      created_at: "2026-12-05T10:15:00Z",
      suggestion: {
        category: "plumbing",
        priority: "medium",
        suggested_action: null,
        instruction_id: null,
      },
      classification: null,
    },
  ];

  const invalid = (fields) =>
    toApiError(422, { detail: fields.map((field) => ({ loc: ["body", field] })) });

  function find(id) {
    const ticket = tickets.find((item) => item.id === Number(id));
    if (!ticket) throw new ApiError(404, NOT_FOUND);
    return ticket;
  }

  return {
    async createTicket(input) {
      const values = {};
      const wrong = [];
      for (const [field, limit] of Object.entries(LIMITS)) {
        values[field] = String(input[field] ?? "").trim();
        if (values[field].length < 1 || values[field].length > limit) wrong.push(field);
      }
      if (wrong.length) throw invalid(wrong);
      const id = Math.max(0, ...tickets.map((item) => item.id)) + 1;
      const ticket = {
        id,
        ...values,
        status: "new",
        created_at: now(),
        suggestion: null,
        classification: null,
      };
      tickets.push(ticket);
      return copy(ticket);
    },
    async listTickets(status) {
      return copy(
        tickets
          .filter((item) => !status || item.status === status)
          .sort((a, b) => b.created_at.localeCompare(a.created_at) || b.id - a.id),
      );
    },
    async getTicket(id) {
      return copy(find(id));
    },
    async requestSuggestion(id) {
      const ticket = find(id);
      if (ticket.status === "classified") throw new ApiError(409, ALREADY_DECIDED);
      if (ticket.status === "new") {
        ticket.suggestion = {
          category: "other",
          priority: "medium",
          suggested_action: null,
          instruction_id: null,
        };
        ticket.status = "suggested";
      }
      return copy(ticket);
    },
    async decide(id, decision) {
      const ticket = find(id);
      if (ticket.status === "new") throw new ApiError(409, NO_SUGGESTION);
      if (ticket.status === "classified") throw new ApiError(409, ALREADY_DECIDED);
      const corrected = decision && decision.decision === "correct";
      if (corrected) {
        const missing = ["category", "priority"].filter((field) => !decision[field]);
        if (missing.length) throw invalid(missing);
      }
      ticket.classification = {
        ...ticket.suggestion,
        ...(corrected ? { category: decision.category, priority: decision.priority } : {}),
        decision: corrected ? "correct" : "approve",
        decided_at: now(),
      };
      ticket.status = "classified";
      return copy(ticket);
    },
  };
})();
