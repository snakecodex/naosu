# API Naosu, wersja 1 (Sprint 1)

Kontrakt między backendem a frontendem, zatwierdzony 4.12.2026. Każda zmiana kontraktu idzie osobnym Pull Requestem z opisem zmiany.

Po uruchomieniu serwera aplikacja jest pod adresem http://127.0.0.1:8000/, a interaktywna dokumentacja API pod http://127.0.0.1:8000/docs.

## Zasady ogólne

- Dane w formacie JSON, kodowanie UTF-8.
- Czas w formacie ISO 8601 w UTC, np. `2026-12-05T10:15:00Z`.
- Backend serwuje pliki z folderu `frontend/` pod adresem `/`. Frontend i API mają ten sam adres, więc CORS nie jest potrzebny. We frontendzie używamy ścieżek względnych, np. `fetch("/tickets")`.
- Dane są w pamięci serwera. Po restarcie, także po automatycznym przeładowaniu przy zmianie kodu, zgłoszenia znikają, a numeracja zaczyna się od 1. Serwer działa w jednym procesie.
- Zmiany statusu są niepodzielne: z dwóch równoczesnych żądań zmieniających ten sam status jedno dostaje odpowiedź 200, a drugie 409.
- Pola spoza kontraktu w body żądania dają błąd 422.

## Słowniki

Kody w API są po angielsku. Polskie etykiety pokazuje tylko frontend.

| Pole | Kod | Etykieta we frontendzie |
|---|---|---|
| category | `electrical` | Elektryka |
| category | `plumbing` | Hydraulika |
| category | `heating_cooling` | Ogrzewanie i klimatyzacja |
| category | `appliances` | Urządzenia |
| category | `furniture` | Meble i wyposażenie |
| category | `it_network` | IT i sieć |
| category | `other` | Inne |
| priority | `low` | Niski |
| priority | `medium` | Średni |
| priority | `high` | Wysoki |
| status | `new` | Nowe |
| status | `suggested` | Czeka na decyzję |
| status | `classified` | Sklasyfikowane |
| decision | `approve` | Zatwierdzone |
| decision | `correct` | Poprawione |

Etykiety pól do komunikatów o błędach: `title` Tytuł, `description` Opis, `location` Miejsce, `category` Kategoria, `priority` Priorytet.

Przejścia statusu: `new` → `suggested` (po propozycji AI) → `classified` (po decyzji człowieka). Innych przejść nie ma.

## Zgłoszenie (Ticket)

| Pole | Typ | Opis |
|---|---|---|
| `id` | liczba całkowita | numer nadawany przez serwer, od 1 |
| `title` | tekst | od 1 do 120 znaków |
| `description` | tekst | od 1 do 2000 znaków |
| `location` | tekst | od 1 do 120 znaków, np. „Pokój 204” |
| `status` | tekst | `new`, `suggested` albo `classified` |
| `created_at` | czas | kiedy serwer przyjął zgłoszenie |
| `suggestion` | obiekt albo `null` | propozycja AI; `null` przy statusie `new` |
| `classification` | obiekt albo `null` | decyzja człowieka; `null` przed decyzją |

Propozycja (`suggestion`) ma 4 pola: `category`, `priority`, `suggested_action`, `instruction_id`. W Sprincie 1 `suggested_action` i `instruction_id` są zawsze `null`.

Klasyfikacja (`classification`) ma te same 4 pola oraz `decision` (`approve` albo `correct`) i `decided_at`. Po decyzji pierwotna propozycja zostaje w polu `suggestion`, więc widać, co zaproponowało AI, a co zdecydował człowiek.

Przykład, status `new`:

```json
{
  "id": 1,
  "title": "Cieknie kran",
  "description": "W łazience kapie woda z kranu.",
  "location": "Pokój 204",
  "status": "new",
  "created_at": "2026-12-05T10:15:00Z",
  "suggestion": null,
  "classification": null
}
```

Przykład, status `suggested`:

```json
{
  "id": 1,
  "title": "Cieknie kran",
  "description": "W łazience kapie woda z kranu.",
  "location": "Pokój 204",
  "status": "suggested",
  "created_at": "2026-12-05T10:15:00Z",
  "suggestion": {
    "category": "plumbing",
    "priority": "medium",
    "suggested_action": null,
    "instruction_id": null
  },
  "classification": null
}
```

Przykład, status `classified` po poprawce (człowiek podniósł priorytet):

```json
{
  "id": 1,
  "title": "Cieknie kran",
  "description": "W łazience kapie woda z kranu.",
  "location": "Pokój 204",
  "status": "classified",
  "created_at": "2026-12-05T10:15:00Z",
  "suggestion": {
    "category": "plumbing",
    "priority": "medium",
    "suggested_action": null,
    "instruction_id": null
  },
  "classification": {
    "category": "plumbing",
    "priority": "high",
    "suggested_action": null,
    "instruction_id": null,
    "decision": "correct",
    "decided_at": "2026-12-05T10:20:00Z"
  }
}
```

## Błędy

Przy 404 i 409 pole `detail` jest tekstem, który frontend może pokazać wprost:

```json
{"detail": "Nie ma takiego zgłoszenia."}
```

```json
{"detail": "Najpierw poproś AI o propozycję."}
```

```json
{"detail": "Decyzja w tym zgłoszeniu już zapadła."}
```

Przy 422 (błąd walidacji) pole `detail` jest listą w formacie FastAPI. Frontend bierze ostatni element `loc` jako nazwę pola i pokazuje jego etykietę ze słownika, np. „Popraw pole: Tytuł”.

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "title"],
      "msg": "String should have at least 1 character",
      "input": ""
    }
  ]
}
```

We frontendzie: `Array.isArray(detail)` odróżnia błąd 422 od pozostałych.

## Adresy

### 1. `POST /tickets`: przyjęcie zgłoszenia

Body:

```json
{"title": "Cieknie kran", "description": "W łazience kapie woda z kranu.", "location": "Pokój 204"}
```

Białe znaki na początku i na końcu pól są obcinane. Pole puste po obcięciu albo za długie daje 422.

Wynik: 201 i Ticket ze statusem `new`.

### 2. `GET /tickets`: lista zgłoszeń

Parametr opcjonalny: `status` (`new`, `suggested` albo `classified`), np. `/tickets?status=suggested`. Inna wartość daje 422.

Wynik: 200 i lista Ticket od najnowszych (`created_at` malejąco, przy równym czasie `id` malejąco). Brak zgłoszeń: pusta lista `[]`.

### 3. `GET /tickets/{id}`: jedno zgłoszenie

Wynik: 200 i Ticket. Brak zgłoszenia: 404. `id`, które nie jest liczbą całkowitą: 422.

### 4. `POST /tickets/{id}/suggest`: propozycja AI

Bez body.

- Status `new`: AI tworzy propozycję. Wynik: 200 i Ticket ze statusem `suggested`.
- Status `suggested`: propozycja się nie zmienia. Wynik: 200 i ten sam Ticket. Dzięki temu nikt nie zatwierdzi propozycji, której nie widział.
- Status `classified`: 409.
- Brak zgłoszenia: 404.

### 5. `POST /tickets/{id}/decision`: decyzja człowieka

Zatwierdzenie, body dokładnie takie:

```json
{"decision": "approve"}
```

Klasyfikacja jest kopią propozycji. Dodatkowe pola dają 422.

Poprawka:

```json
{"decision": "correct", "category": "plumbing", "priority": "high"}
```

`category` i `priority` są wymagane. `suggested_action` i `instruction_id` można pominąć albo wysłać jako `null`; w Sprincie 1 inna wartość daje 422.

Wynik: 200 i Ticket ze statusem `classified`.

Status inny niż `suggested`: 409 (przy `new` najpierw potrzebna jest propozycja, przy `classified` decyzja już zapadła). Brak zgłoszenia: 404.

## Poza wersją 1

Logowanie, edycja i usuwanie zgłoszeń, dalsza obsługa usterki (w toku, naprawione) oraz wypełnianie `suggested_action` i `instruction_id` przez AI (Sprint 2).
