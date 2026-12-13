# Raport z kontroli bezpieczeństwa – linter bezpieczeństwa

Raport obejmuje dwie części projektu:

1. **Backend (Python)** – Bandit,
2. **Frontend (TypeScript/React)** – ESLint z wtyczkami bezpieczeństwa (sekcja
   [Frontend](#frontend--eslint)).

## Backend – Bandit

**Data:** 2026-12-13  
**Narzędzie:** Bandit `1.9.4` (linter bezpieczeństwa dla Pythona, `requirements-security.txt`)  
**Środowisko:** Windows, Python `3.15.0`  
**Zakres:** `app/`, `db/` (w tym migracje Alembic), `tests/`, `run.py` – 2292 linie kodu  
**Konfiguracja:** `pyproject.toml`, sekcja `[tool.bandit.assert_used]`  
**Polecenie:**

```powershell
.venv\Scripts\python.exe -m bandit -c pyproject.toml -r app db tests run.py
```

---

## Podsumowanie

| | Przed poprawkami | Po poprawkach |
|---|---:|---:|
| Zgłoszenia High | 0 | 0 |
| Zgłoszenia Medium | 0 | 0 |
| Zgłoszenia Low | 110 | 0 |
| Wyciszone pojedynczo (`# nosec <ID>`) | 0 | 20 |
| Pominięte w konfiguracji (B101 tylko w plikach testów) | 0 | 90 |
| Ostrzeżenia parsera Pythona podczas skanu | 1 | 0 |
| Kod wyjścia Bandit | 1 | 0 |

Bandit nie wykrył podatności o poziomie Medium ani High. Wszystkie 110 zgłoszeń
miało poziom Low i po analizie okazały się fałszywymi alarmami albo
konstrukcjami wymaganymi przez testy. Dodatkowo skan ujawnił jeden rzeczywisty
błąd w migracji (pozycja 21), który został poprawiony w kodzie.

### Zasady wyciszania

- Nie wyciszono całych reguł dla kodu aplikacji. Każde zgłoszenie w `app/`,
  `db/` i `run.py` zostało wyciszone osobno komentarzem `# nosec <ID>` z
  uzasadnieniem w tej samej linii, np.
  `token_type="Bearer",  # nosec B106 # typ tokena OAuth2, nie haslo`.
- Komentarz `# nosec` zawsze podaje identyfikator reguły, więc wycisza tylko tę
  jedną regułę w tej jednej linii. Inne reguły na tej linii nadal działają.
- Jedyny wyjątek konfiguracyjny to reguła B101 (`assert_used`), pominięta
  **wyłącznie** w plikach `tests/test_*.py` i `tests/conftest.py`. pytest opiera
  się na instrukcji `assert`, a testy nie trafiają do kodu produkcyjnego.
  B101 pozostaje aktywna dla `app/`, `db/` i `run.py`.

---

## Tabela zgłoszeń

| Lp. | Narzędzie | Identyfikator | Miejsce występowania | Opis ryzyka | Podjęta decyzja | Sposób weryfikacji |
|---:|---|---|---|---|---|---|
| 1 | Bandit | B404 `blacklist` (CWE-78) | `run.py:1` | Import modułu `subprocess` może prowadzić do wstrzyknięcia poleceń systemowych, jeśli argumenty pochodzą od użytkownika. | Uzasadniony fałszywy alarm. `run.py` to lokalny skrypt startowy dewelopera, który uruchamia tylko `pip install` i `flask run` ze stałymi argumentami. Wyciszono pojedynczo: `# nosec B404`. | Bandit nie zgłasza B404 dla `run.py:1`; licznik „skipped due to #nosec” obejmuje to zgłoszenie. |
| 2 | Bandit | B603 `subprocess_without_shell_equals_true` (CWE-78) | `run.py:26` | Wywołanie `subprocess.check_call` może wykonać niezaufane dane wejściowe. | Uzasadniony fałszywy alarm. Lista argumentów jest stała (ścieżka do `.venv`, `pip install -r requirements.txt`), bez `shell=True` i bez danych od użytkownika. Wyciszono pojedynczo: `# nosec B603`. | Bandit nie zgłasza B603 dla `run.py:26`. |
| 3 | Bandit | B603 `subprocess_without_shell_equals_true` (CWE-78) | `run.py:40` | Jak wyżej. | Uzasadniony fałszywy alarm. Stałe argumenty `python -m flask --app app run`, bez `shell=True`. Wyciszono pojedynczo: `# nosec B603`. | Bandit nie zgłasza B603 dla `run.py:40`. |
| 4 | Bandit | B106 `hardcoded_password_funcarg` (CWE-259) | `app/api/auth.py:132` (endpoint `/api/auth/refresh`) | Hasło lub sekret wpisany na stałe w argumencie funkcji. | Uzasadniony fałszywy alarm. `token_type="Bearer"` to standardowy typ tokena z RFC 6750 zwracany klientowi, a nie sekret. Bandit reaguje na słowo `token` w nazwie argumentu. Wyciszono pojedynczo: `# nosec B106`. | Bandit nie zgłasza B106 dla `auth.py:132`; testy `tests/test_auth.py` przechodzą. |
| 5 | Bandit | B106 `hardcoded_password_funcarg` (CWE-259) | `app/api/auth.py:147` (funkcja `_tokens`, logowanie i rejestracja) | Jak wyżej. | Uzasadniony fałszywy alarm, jak w poz. 4. Wyciszono pojedynczo: `# nosec B106`. | Bandit nie zgłasza B106 dla `auth.py:147`; testy przechodzą. |
| 6 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/conftest.py:32` | Sekret wpisany na stałe w kodzie. | Uzasadniony fałszywy alarm. `SECRET_KEY="integration-test-secret"` to klucz używany tylko w testach, a nie produkcyjny (ten jest w `.env`). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 7 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/conftest.py:47` | Jak wyżej. | Uzasadniony fałszywy alarm (`SECRET_KEY="unit-test-secret"` dla testów jednostkowych). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 8 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/conftest.py:65` | Jak wyżej. | Uzasadniony fałszywy alarm (`SECRET_KEY` aplikacji testowej). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 9 | Bandit | B107 `hardcoded_password_default` (CWE-259) | `tests/conftest.py:98` (fixture `register_user`) | Domyślna wartość parametru `password` wpisana na stałe. | Uzasadniony fałszywy alarm. `password="correct-password"` to hasło użytkownika tworzonego na potrzeby testu w izolowanym kontenerze PostgreSQL. Wyciszono pojedynczo: `# nosec B107`. | Bandit nie zgłasza B107 dla tej linii. |
| 10 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_auth.py:22` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm (dane testowe rejestracji). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 11 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_auth.py:48` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm (test odrzucenia błędnego e-maila). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 12 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_auth.py:203` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm (parametr testu walidacji typów). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 13 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_auth.py:204` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm (celowo niepoprawne hasło typu `int` w teście walidacji). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 14 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_security.py:61` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm (celowo za krótkie hasło `"short"` w teście polityki haseł). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 15 | Bandit | B106 `hardcoded_password_funcarg` (CWE-259) | `tests/test_security.py:66` | Hasło wpisane na stałe w argumencie funkcji. | Uzasadniony fałszywy alarm (hasło użytkownika testowego). Wyciszono pojedynczo: `# nosec B106`. | Bandit nie zgłasza B106 dla tej linii. |
| 16 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_security.py:71` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm (celowo za krótkie nowe hasło w teście zmiany hasła). Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 17 | Bandit | B106 `hardcoded_password_funcarg` (CWE-259) | `tests/test_seed.py:21` | Hasło wpisane na stałe w argumencie funkcji. | Uzasadniony fałszywy alarm (hasło konta tworzonego przez seed w teście). Wyciszono pojedynczo: `# nosec B106`. | Bandit nie zgłasza B106 dla tej linii. |
| 18 | Bandit | B106 `hardcoded_password_funcarg` (CWE-259) | `tests/test_seed.py:27` | Jak wyżej. | Uzasadniony fałszywy alarm, jak w poz. 17. Wyciszono pojedynczo: `# nosec B106`. | Bandit nie zgłasza B106 dla tej linii. |
| 19 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_unit.py:20` | Hasło wpisane na stałe. | Uzasadniony fałszywy alarm. To porównanie hasha z hasłem jawnym w teście `hash_password`. Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 20 | Bandit | B105 `hardcoded_password_string` (CWE-259) | `tests/test_unit.py:129` | Token wpisany na stałe. | Uzasadniony fałszywy alarm. `"refresh-token"` to wartość zwracana przez mock generatora tokenów. Wyciszono pojedynczo: `# nosec B105`. | Bandit nie zgłasza B105 dla tej linii. |
| 21 | Bandit (ostrzeżenie parsera Pythona podczas skanu) | `SyntaxWarning: invalid escape sequence '\.'` | `db/migrations/versions/20261111_0001_create_schema.py:34` (ciąg SQL otwarty w linii 24) | Nieprawidłowa sekwencja `\.` w zwykłym ciągu znaków. Dziś Python zostawia ją bez zmian, ale kolejne wersje Pythona zgłoszą błąd składni i migracja tworząca schemat przestanie się uruchamiać. | **Poprawka w kodzie.** Ciąg SQL zamieniono na surowy ciąg `r"""..."""`. Treść wysyłana do bazy (regex `CHECK` dla e-maila) jest identyczna bajt po bajcie. | Ostrzeżenie zniknęło z wyniku Bandit; `python -W error` kompiluje plik bez błędu; porównano wygenerowany SQL przed i po zmianie (identyczny); `pytest` – 30/30 PASSED (w tym migracje na PostgreSQL w testcontainers). |
| 22 | Bandit | B101 `assert_used` (CWE-703) ×2 | `tests/conftest.py`: 35, 107 | `assert` jest usuwany przy uruchomieniu z `python -O`, więc kontrola opierająca się na nim przestaje działać. | Uzasadnione pominięcie. pytest wymaga `assert` w testach, a testy nie są uruchamiane z `-O` ani wdrażane. B101 pominięto tylko dla plików testów (`[tool.bandit.assert_used] skips`); dla kodu aplikacji reguła działa dalej. | Bandit z `-c pyproject.toml` nie zgłasza B101 w `tests/`; bez konfiguracji zgłoszenia są widoczne (kontrola, że reguła działa). |
| 23 | Bandit | B101 `assert_used` (CWE-703) ×35 | `tests/test_auth.py`: 29, 31, 32, 33, 37, 38, 39, 51, 52, 56, 69, 76, 78, 84, 90, 96, 114, 117, 120, 127, 129, 130, 141, 142, 155, 169, 173, 177, 180, 185, 186, 187, 194, 196, 209 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |
| 24 | Bandit | B101 `assert_used` (CWE-703) ×4 | `tests/test_database.py`: 36, 37, 38, 39 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |
| 25 | Bandit | B101 `assert_used` (CWE-703) ×3 | `tests/test_health.py`: 9, 10, 11 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |
| 26 | Bandit | B101 `assert_used` (CWE-703) ×11 | `tests/test_security.py`: 28, 45, 46, 47, 51, 52, 63, 64, 75, 76, 82 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |
| 27 | Bandit | B101 `assert_used` (CWE-703) ×6 | `tests/test_seed.py`: 38, 39, 40, 41, 42, 43 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |
| 28 | Bandit | B101 `assert_used` (CWE-703) ×13 | `tests/test_tickets.py`: 29, 32, 35, 36, 43, 44, 51, 56, 57, 61, 62, 65, 68 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |
| 29 | Bandit | B101 `assert_used` (CWE-703) ×16 | `tests/test_unit.py`: 20, 21, 28, 42, 43, 81, 82, 89, 90, 107, 108, 129, 130, 131, 168, 169 | Jak w poz. 22. | Jak w poz. 22. | Jak w poz. 22. |

---

## Weryfikacja końcowa

1. `bandit -c pyproject.toml -r app db tests run.py`: 0 zgłoszeń (Low/Medium/High),
   20 zgłoszeń wyciszonych pojedynczo, kod wyjścia `0`.
2. `pytest -v`: 30/30 testów PASSED. Komentarze `# nosec` i poprawka migracji
   nie zmieniły działania aplikacji.

Uwaga: Bandit 1.9.4 wypisuje ostrzeżenia `nosec encountered (...), but no failed
test` dla pozostałych linii instrukcji wielolinijkowych, w których jest
wyciszone zgłoszenie. To komunikaty diagnostyczne narzędzia; nie są zgłoszeniami
i nie wpływają na wynik ani kod wyjścia.

---

## Frontend – ESLint

**Data:** 2026-12-13  
**Środowisko:** Windows, Node.js `24.22.0`, npm `11.19.1`  
**Zakres:** `frontend/` – 25 plików (`src/**/*.ts(x)`, `vite.config.ts`, `eslint.config.js`); pomijane `dist/`, `node_modules/`  
**Konfiguracja:** `frontend/eslint.config.js`  
**Polecenie:**

```powershell
cd frontend
npm run lint:security   # = eslint . --max-warnings 0
```

### Narzędzia i reguły

| Pakiet | Wersja | Co sprawdza |
|---|---|---|
| `eslint` | 9.39.5 | Silnik lintera + reguły wbudowane: `no-eval`, `no-implied-eval`, `no-new-func`, `no-script-url` |
| `eslint-plugin-security` | 4.2.1 | Konfiguracja `recommended`: m.in. `detect-object-injection`, `detect-non-literal-regexp` (ReDoS), `detect-eval-with-expression`, `detect-unsafe-regex`, `detect-possible-timing-attacks` |
| `eslint-plugin-no-unsanitized` | 4.1.5 | Konfiguracja `recommended`: przypisania do `innerHTML`/`outerHTML` i wywołania `insertAdjacentHTML`, `document.write` (XSS w DOM) |
| `eslint-plugin-react` | 7.37.5 | Tylko reguły bezpieczeństwa: `no-danger` (`dangerouslySetInnerHTML`), `no-danger-with-children`, `jsx-no-script-url`, `jsx-no-target-blank` (tabnabbing), `no-find-dom-node`, `iframe-missing-sandbox` |
| `typescript-eslint` | 8.75.0 | Parser – pozwala ESLint czytać pliki `.ts`/`.tsx` (sam nie zgłasza problemów) |

Reguły stylu i jakości kodu są celowo wyłączone – konfiguracja służy wyłącznie
kontroli bezpieczeństwa. Opcja `reportUnusedDisableDirectives: "error"` zgłasza
każde zbędne wyciszenie (`eslint-disable`), a `--max-warnings 0` sprawia, że
ostrzeżenia z `eslint-plugin-security` także kończą skan kodem `1`.

### Wynik

| | Wynik |
|---|---:|
| Przeanalizowane pliki | 25 |
| Zgłoszenia (error) | 0 |
| Zgłoszenia (warning) | 0 |
| Wyciszenia (`eslint-disable`) | 0 |
| Kod wyjścia | 0 |

ESLint nie zgłosił żadnego problemu w kodzie frontendu, więc tabela zgłoszeń dla
tej części jest pusta. Frontend wyświetla dane z API wyłącznie przez JSX
(React automatycznie escapuje tekst), nie używa `dangerouslySetInnerHTML`,
`innerHTML`, `eval` ani dynamicznych wyrażeń regularnych.

### Kontrola działania reguł

Brak zgłoszeń mógłby oznaczać źle skonfigurowany linter, dlatego sprawdzono go
tymczasowym plikiem `src/__canary.tsx` z celowo niebezpiecznym kodem (plik
usunięto po teście). ESLint zgłosił 9 problemów – każda grupa reguł działa:

| Wzorzec w pliku testowym | Reguła, która zgłosiła |
|---|---|
| `document.body.innerHTML = html` | `no-unsanitized/property` |
| `eval(html)` | `no-eval`, `security/detect-eval-with-expression` |
| `o[k]` (klucz od użytkownika) | `security/detect-object-injection` |
| `new RegExp(k)` | `security/detect-non-literal-regexp` |
| `<a href="javascript:..." target="_blank">` | `react/jsx-no-script-url`, `no-script-url`, `react/jsx-no-target-blank` |
| `dangerouslySetInnerHTML` | `react/no-danger` |

