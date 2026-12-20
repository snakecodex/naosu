# Sprint 1 (5.12 do 12.12.2026)

## Cel
Działający szkielet Naosu: przyjęcie zgłoszenia, propozycja AI (w tym sprincie atrapa) i decyzja człowieka, z frontendem i API pod jednym adresem.

## Zrobione
| Zadanie | Co | Pull Request |
|---|---|---|
| SF-01 | szkielet repozytorium | na main |
| SF-02 | licencja MIT i kontrola CI (ruff, pytest) | na main |
| SF-03 | kontrakt API v1 (docs/api.md) i modele danych | #1 |
| SF-07 | serwowanie frontendu i szkielet (index.html, api.js, app.js) | #2 |
| SF-04 | pamięć zgłoszeń, adresy 1 do 3 | #3 |
| SF-05 | atrapa AI i propozycja, adres 4 | #4 |
| SF-06 | decyzja człowieka (zatwierdź albo popraw), adres 5 | #5 |

Wszystkie pięć Pull Requestów jest scalonych do `main` (16.12.2026), w kolejności #1, #2, #3, #4, #5.

## Adresy API (docs/api.md)
1. `POST /tickets`: przyjęcie zgłoszenia.
2. `GET /tickets`: lista zgłoszeń, od najnowszych, z filtrem statusu.
3. `GET /tickets/{id}`: jedno zgłoszenie.
4. `POST /tickets/{id}/suggest`: propozycja AI (category, priority, suggested_action, instruction_id; w Sprincie 1 dwa ostatnie pola są puste).
5. `POST /tickets/{id}/decision`: decyzja człowieka, `approve` albo `correct`.

## Jak uruchomić
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```
Aplikacja: http://127.0.0.1:8000/ (frontend i API pod jednym adresem). Dane są w pamięci procesu i znikają po restarcie.

## Testy (20.12.2026, `main` po scaleniu)
`ruff check .` i `ruff format --check .` bez uwag, `pytest`: 54 testy przechodzą. Kontrola CI na GitHubie jest zielona po każdym scaleniu. Jedno ostrzeżenie (starlette o module httpx) pochodzi z biblioteki, nie z kodu projektu.

## Czego sprint 1 nie obejmuje
- Ekranów frontendu: `index.html` ma trzy sekcje z miejscem na formularz, listę i decyzję. Cały przepływ działa na razie przez API, np. w `/docs`.
- Trwałego zapisu: zgłoszenia są w pamięci, SQLite jest planowane.
- Lokalnego modelu i instrukcji urządzeń: propozycję daje atrapa na słowach kluczowych, a `suggested_action` i `instruction_id` są puste.

## Sprint 2 (12.12 do 19.12)
- Sekcje frontendu SF-08, SF-09 i SF-10, potem próba całego przepływu (SF-11).
- Zapis zgłoszeń w SQLite zamiast w pamięci.
- Lokalny model w miejscu atrapy (ta sama funkcja co w app/mock_llm.py).
- Raport INF 10 do 20.12.
