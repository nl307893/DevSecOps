# Raport z kontroli bezpieczeństwa

Raport obejmuje dwa rodzaje analizy dla obu części projektu:

| | Linter bezpieczeństwa | SCA (analiza zależności) |
|---|---|---|
| **Backend (Python)** | Bandit ([sekcja](#backend--bandit)) | pip-audit ([sekcja](#sca--analiza-zależności)) |
| **Frontend (TypeScript/React)** | ESLint ([sekcja](#frontend--eslint)) | npm audit ([sekcja](#sca--analiza-zależności)) |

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


---

## SCA – analiza zależności

**Data:** 2026-12-14  
**Narzędzia:**

| Narzędzie | Wersja | Część | Co skanuje |
|---|---|---|---|
| `pip-audit` | 2.10.1 | backend | `requirements.txt` i `requirements-dev.txt` wraz z zależnościami przechodnimi; bazy PyPI Advisory (PYSEC) i OSV/GitHub (GHSA) |
| `npm audit` | wbudowany w npm 11.19.1 | frontend | `frontend/package-lock.json` (wszystkie zależności, także przechodnie i deweloperskie); baza GitHub Advisory |

**Polecenia:**

```powershell
.venv\Scripts\python.exe -m pip_audit -r requirements.txt
.venv\Scripts\python.exe -m pip_audit -r requirements-dev.txt
cd frontend
npm audit
```

### Podsumowanie

| | Przed | Po |
|---|---:|---:|
| `pip-audit` – `requirements.txt` | 26 wpisów (19 unikalnych podatności w 3 pakietach) | 0 |
| `pip-audit` – `requirements-dev.txt` (dodatkowo) | 2 wpisy (1 unikalna podatność w 1 pakiecie) | 0 |
| `npm audit` – `frontend/package-lock.json` | 2 pakiety (4 podatności: 1 high, 3 moderate) | 0 |
| Wyciszone podatności | – | 0 |

`pip-audit` wypisuje tę samą podatność dwa razy, gdy występuje w dwóch bazach
(PYSEC i GHSA) – w tabeli każda podatność występuje raz. Żadnej podatności nie
wyciszono: wszystkie zostały usunięte przez aktualizację bibliotek.

### Tabela zgłoszeń

| Lp. | Narzędzie | Identyfikator | Miejsce występowania | Opis ryzyka | Podjęta decyzja | Sposób weryfikacji |
|---:|---|---|---|---|---|---|
| 1 | pip-audit | PYSEC-2026-2151 / CVE-2026-27205 / GHSA-68rp-wp8r-4726 | `Flask==3.1.1` (`requirements.txt`) | Przy niektórych odwołaniach do obiektu `session` (np. operator `in`) Flask nie ustawia nagłówka `Vary: Cookie`, więc cache pośredniczący może zwrócić odpowiedź jednego użytkownika innemu. Aplikacja używa JWT w nagłówku, a nie sesji Flask, więc ryzyko jest niskie. | Aktualizacja biblioteki do `Flask==3.1.3`. | `pip-audit -r requirements.txt` – brak podatności; `pytest` 30/30. |
| 2 | pip-audit | PYSEC-2026-2270 / CVE-2026-28684 / GHSA-mf9w-mj56-hr94 | `python-dotenv==1.1.0` (`requirements.txt`) | `set_key()`/`unset_key()` podążają za dowiązaniami symbolicznymi przy zapisie `.env` – lokalny atakujący może nadpisać dowolny plik. Aplikacja używa tylko `load_dotenv()` (odczyt), więc ryzyko jest niskie. | Aktualizacja biblioteki do `python-dotenv==1.2.4`. | Jak w poz. 1. |
| 3 | pip-audit | PYSEC-2026-120 / CVE-2026-32597 / GHSA-752w-5fwx-jx9f | `PyJWT==2.10.1` (`requirements.txt`) | PyJWT nie sprawdza nagłówka `crit` (RFC 7515) i akceptuje tokeny z nieznanymi rozszerzeniami krytycznymi. | Aktualizacja biblioteki do `PyJWT==2.15.1` (poz. 3–19). | Jak w poz. 1; testy JWT (`test_unit.py`, `test_auth.py`) przechodzą. |
| 4 | pip-audit | PYSEC-2025-183 / CVE-2025-45768 | `PyJWT==2.10.1` | „Słabe szyfrowanie” – brak wymuszenia minimalnej długości klucza HMAC. Podatność kwestionowana przez autorów biblioteki (długość klucza wybiera aplikacja); brak wersji z poprawką w bazie. | Aktualizacja do `PyJWT==2.15.1` – wpis dotyczy tylko wersji 2.10.1, a nowa wersja ostrzega (`InsecureKeyLengthWarning`) o kluczach < 32 bajtów. Dzięki temu ostrzeżeniu wydłużono klucze `SECRET_KEY` w testach (`tests/conftest.py`, `tests/test_unit.py`) do ≥ 32 bajtów. | `pip-audit` – brak wpisu; `pytest` bez `InsecureKeyLengthWarning`. |
| 5 | pip-audit | PYSEC-2026-179 / CVE-2026-48526 / GHSA-xgmm-8j9v-c9wx | `PyJWT==2.10.1` | Pomylenie algorytmów: przy dopuszczeniu jednocześnie HMAC i algorytmu asymetrycznego klucz publiczny może posłużyć jako sekret HMAC (podrobienie tokena). Aplikacja dopuszcza wyłącznie `HS256` (`app/auth/service.py:55`), więc nie jest podatna. | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 6 | pip-audit | PYSEC-2026-175 / CVE-2026-48522 / GHSA-993g-76c3-p5m4 | `PyJWT==2.10.1` | `PyJWKClient` przekazuje URI do `urlopen()` bez ograniczenia schematów (`file:`, `ftp:`, `data:`) – SSRF / odczyt plików. Aplikacja nie używa `PyJWKClient`. | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 7 | pip-audit | PYSEC-2026-177 / CVE-2026-48524 / GHSA-fhv5-28vv-h8m8 | `PyJWT==2.10.1` | `PyJWKClient` pobiera JWKS dla każdego nieznanego `kid` bez limitu – DoS przez zalew zapytań. Nie dotyczy (brak `PyJWKClient`). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 8 | pip-audit | PYSEC-2026-178 / CVE-2026-48525 / GHSA-w7vc-732c-9m39 | `PyJWT==2.10.1` | Tokeny z `b64: false` (RFC 7797) – zbędne dekodowanie dużego payloadu przed walidacją (zużycie zasobów). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 9 | pip-audit | PYSEC-2026-176 / CVE-2026-48523 / GHSA-jq35-7prp-9v3f | `PyJWT==2.10.1` | Obejście listy dozwolonych algorytmów przy weryfikacji kluczem `PyJWK`. Aplikacja przekazuje klucz jako tekst, nie `PyJWK`. | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 10 | pip-audit | PYSEC-2026-4145 / CVE-2026-102268 / GHSA-ffc3-869f-jxw9 | `PyJWT==2.10.1` | Pomylenie algorytmów przy kluczu PEM i liście mieszającej HMAC z algorytmem asymetrycznym. Nie dotyczy (tylko `HS256`). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 11 | pip-audit | PYSEC-2026-4149 / CVE-2026-102271 / GHSA-p4g4-x82p-q773 | `PyJWT==2.10.1` | Klucz asymetryczny w formacie DER omija blokadę użycia go jako sekretu HMAC. Nie dotyczy (tylko `HS256`, sekret tekstowy). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 12 | pip-audit | PYSEC-2026-4152 / CVE-2026-102274 / GHSA-w6j9-cwv2-h6wq | `PyJWT==2.10.1` | Jeden uszkodzony klucz RSA w zbiorze JWK przerywa parsowanie całego zbioru (DoS). Nie dotyczy (brak JWKS). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 13 | pip-audit | PYSEC-2026-4144 / CVE-2026-102267 / GHSA-9v7f-9g4p-ffgj | `PyJWT==2.10.1` | `PyJWKClient` podąża za przekierowaniami HTTP bez walidacji hosta. Nie dotyczy (brak `PyJWKClient`). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 14 | pip-audit | PYSEC-2026-4148 / CVE-2026-102270 / GHSA-jwrc-g2q2-pq5p | `PyJWT==2.10.1` | ReDoS w `is_pem_format` – duże zużycie CPU dla spreparowanego certyfikatu. | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 15 | pip-audit | PYSEC-2026-4140 / CVE-2026-101917 / GHSA-2gx3-rcp4-g85q | `PyJWT==2.10.1` | Niepełna poprawka CVE-2026-48524 – nadal brak limitu zapytań JWKS w `PyJWKClient`. Nie dotyczy (brak `PyJWKClient`). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 16 | pip-audit | PYSEC-2026-4141 / CVE-2026-101918 / GHSA-42vr-xj54-vc7v | `PyJWT==2.10.1` | `get_signing_key_from_jwt` parsuje niezweryfikowany payload przed sprawdzeniem podpisu (DoS dużym JSON-em). Nie dotyczy (brak `PyJWKClient`). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 17 | pip-audit | PYSEC-2026-4147 / CVE-2026-102269 / GHSA-hxm8-2xgr-2p9m | `PyJWT==2.10.1` | PyJWT akceptuje znaki spoza alfabetu Base64URL w podpisie – ten sam token ma wiele postaci, co pozwala ominąć listy unieważnionych tokenów oparte na hashu tokena. Aplikacja unieważnia refresh tokeny (losowe, nie JWT), więc ryzyko jest niskie. | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 18 | pip-audit | PYSEC-2026-4183 / CVE-2026-102275 / GHSA-x33g-cr3x-6449 | `PyJWT==2.10.1` | Import prywatnego klucza OKP (EdDSA) nie sprawdza zgodności części `x` i `d`. Nie dotyczy (brak EdDSA). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 19 | pip-audit | GHSA-pxh4-856f-4h89 | `PyJWT==2.10.1` | `HMACAlgorithm.from_jwk` akceptuje pusty klucz `k` – podpis HMAC z pustym kluczem przechodzi weryfikację. Nie dotyczy (brak JWK). | Aktualizacja do `PyJWT==2.15.1`. | Jak w poz. 3. |
| 20 | pip-audit | PYSEC-2026-1845 / CVE-2025-71176 / GHSA-6w46-j5rx-g56g | `pytest==8.3.5` (`requirements-dev.txt`) | Na systemach UNIX pytest używa przewidywalnego katalogu `/tmp/pytest-of-{user}` – inny lokalny użytkownik może spowodować DoS lub eskalację uprawnień. Dotyczy maszyn deweloperskich i runnera CI, nie aplikacji. | Aktualizacja biblioteki do `pytest==9.0.3` (nowa wersja główna). | `pip-audit -r requirements-dev.txt` – brak podatności; `pytest` 30/30 na nowej wersji. |
| 21 | npm audit | GHSA-x8j4-g9rr-8j87 (high) | `react-router@6.30.6` (zależność `react-router-dom@6.30.6`, `frontend/package-lock.json`) | Wielomianowy ReDoS w `matchPath`/`matchRoutes` przy obsłudze końcowych ukośników – długi adres URL może zablokować kartę przeglądarki. | Aktualizacja biblioteki `react-router-dom` do `^7.18.7` (poz. 21–24). Poprawka istnieje tylko w v7, więc wymagała zmiany wersji głównej; API użyte w projekcie (`BrowserRouter`, `Routes`, `Route`, `Link`, `NavLink`, `Navigate`, `Outlet`, `useNavigate`, `useParams`) działa w v7 bez zmian w kodzie. | `npm audit` – 0 podatności; `npm run build` (TypeScript + Vite) bez błędów; `npm run lint:security` – 0 zgłoszeń; test w przeglądarce (Playwright, API zamockowane): 9 tras renderuje się poprawnie, strażnicy ról i przekierowania działają, nawigacja `<Link>` działa, brak błędów w konsoli. |
| 22 | npm audit | GHSA-wrjc-x8rr-h8h6 (moderate) | `react-router@6.30.6` | Open redirect przez ukośnik wsteczny w `<Link>` i `useNavigate` (obejście poprawki CVE-2025-68470). Ścieżki w aplikacji są stałe, ale aktualizacja usuwa ryzyko. | Jak w poz. 21. | Jak w poz. 21. |
| 23 | npm audit | GHSA-7m2v-44vx-v55w (moderate) | `react-router@6.30.6` | Open redirect przez znak tabulacji w ścieżkach `redirect()` (obejście normalizacji CVE-2026-53669 / CVE-2026-40181). | Jak w poz. 21. | Jak w poz. 21. |
| 24 | npm audit | GHSA-337j-9hxr-rhxg (moderate, CVSS 6.1) | `react-router@6.30.6` | Wstrzyknięcie dowolnego konstruktora w `deserializeErrors()` przy hydracji SSR. Aplikacja działa jako SPA bez SSR, więc nie jest podatna. | Jak w poz. 21. | Jak w poz. 21. |

### Uwaga

Aktualizacja PyJWT dodała ostrzeżenie o kluczach HMAC krótszych niż 32 bajty.
Domyślna wartość `SECRET_KEY` w `app/__init__.py` (`change-me-in-development`,
24 bajty) służy tylko do pracy lokalnej – w środowisku docelowym `SECRET_KEY`
w `.env` musi mieć co najmniej 32 bajty.
