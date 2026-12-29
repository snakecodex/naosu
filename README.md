# Naosu

Naosu to system zgłaszania usterek dla fikcyjnego hotelu. To projekt studencki.

## Jak to działa

1. Ktoś wysyła zgłoszenie przez formularz: tytuł, opis i miejsce usterki.
2. System proponuje kategorię i priorytet. Na razie propozycję daje atrapa modelu (`LLM_MODE=mock`). Docelowo będzie to lokalny model Bielik uruchamiany przez Ollamę.
3. Człowiek sprawdza propozycję, zatwierdza ją albo poprawia. Klasyfikacja jest zapisywana dopiero po zatwierdzeniu.

## Stos

- Backend: Python 3.12 i FastAPI
- Dane: SQLite przez SQLAlchemy
- Model: atrapa, później Ollama z Bielikiem
- Frontend: czysty HTML, CSS i JavaScript

## Struktura

```
app/
  main.py        aplikacja FastAPI i adresy API
  schemas.py     modele danych (Pydantic)
  store.py       zapis zgłoszeń w bazie SQLite
  mock_llm.py    atrapa modelu językowego
tests/           testy pytest
frontend/        pliki frontendu
docs/api.md      opis API dla frontendu
instructions/    zmyślone instrukcje urządzeń hotelowych (INS-01 do INS-05),
                 w których model szuka odpowiedzi
```

## Jak uruchomić

Potrzebny jest Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Aplikacja (frontend i API pod jednym adresem): http://127.0.0.1:8000/

Interaktywna dokumentacja API: http://127.0.0.1:8000/docs

Serwer działa w jednym procesie (bez opcji `--workers`). Zgłoszenia są w pliku `naosu.db` w folderze, z którego uruchomiono serwer, i zostają po restarcie. Plik jest pominięty przez `.gitignore`. Inne miejsce ustawia zmienna `NAOSU_DB_URL`, np. `sqlite:////tmp/proba.db`. Żeby zacząć od zera, zatrzymaj serwer i usuń plik.

Frontend woła API tylko przez `frontend/api.js`. Przy `USE_MOCK = true` działa atrapa z przykładami z `docs/api.md`, bez serwera; domyślnie jest `false`.

Kontrola kodu lokalnie (to samo sprawdza kontrola przy Pull Requeście):

```bash
ruff check .
ruff format --check .
pytest
```

## Jak pracujemy

- Jedno zadanie to jedna gałąź od `main`, nazwana od zadania, np. `sf-03-api`.
- Zmiany trafiają do `main` tylko przez Pull Request. Bezpośredni push do `main` jest zablokowany.
- Pull Request scalamy dopiero wtedy, gdy kontrola (ruff i pytest) ma zielony wynik.
- Nazwy w kodzie piszemy po angielsku, a opisy commitów i Pull Requestów po polsku.
- W commitach używamy adresu noreply z GitHuba (Settings → Emails), nie prywatnego maila.
- W repozytorium nie ma kluczy, haseł ani prawdziwych danych osobowych. Ustawienia lokalne trzymamy w pliku `.env`, który jest pominięty przez `.gitignore`.

Przebieg pracy nad zadaniem:

```bash
git switch main
git pull
git switch -c sf-XX-krotki-opis
# praca i commity
ruff check . && ruff format --check . && pytest
git push -u origin sf-XX-krotki-opis
# na GitHubie: Pull Request do main
```

## Licencja

Projekt jest udostępniony na licencji MIT. Pełny tekst jest w pliku [LICENSE](LICENSE).
