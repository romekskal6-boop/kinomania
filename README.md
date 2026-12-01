# 🎬 KinoMania — portal kinowy w Django

Pełnoprawny, demonstracyjny system kinowy napisany w **Django**: od repertuaru i wyboru miejsc, przez zakup biletów z płatnością DEMO, bilety PDF z kodem QR i program lojalnościowy, aż po panel obsługi, centrum wsparcia klienta i panel menedżera z raportami CSV.

Projekt powstawał iteracyjnie (ok. 40 wydań, od 2.0 do 43.x) jako praca egzaminacyjna i portfolio. Kod znajduje się w katalogu [`project/`](project/).

> **Charakter projektu:** wszystkie płatności i transakcje są **symulowane (DEMO)**, a zdjęcia wnętrz to koncepcyjne wizualizacje autorskiego kina. Projekt nie jest gotowy do obsługi prawdziwych płatności i klientów bez osobnego wdrożenia i audytu bezpieczeństwa.

---

## Spis treści
1. [Stos technologiczny](#stos-technologiczny)
2. [Architektura (graf)](#architektura)
3. [Co zostało zrobione](#co-zostało-zrobione)
4. [Ścieżka klienta (graf)](#ścieżka-klienta)
5. [Model danych (graf)](#model-danych)
6. [Bezpieczeństwo i spójność rezerwacji](#bezpieczeństwo-i-spójność-rezerwacji)
7. [Instrukcja uruchomienia](#instrukcja-uruchomienia)
8. [Testy](#testy)
9. [Polecenia zarządzania](#polecenia-zarządzania)
10. [Struktura repozytorium](#struktura-repozytorium)
11. [Znane ograniczenia](#znane-ograniczenia)
12. [Historia rozwoju](#historia-rozwoju)

---

## Stos technologiczny

| Warstwa | Technologia |
|---|---|
| Backend | Python 3.12, **Django 5.2 – 6.x** (ORM, auth, admin, sesje, testy) |
| Baza danych | SQLite (plik lokalny, tworzony przez `migrate`) |
| Frontend | Szablony Django, własny CSS (motyw *Matrix Neon Premium*), JavaScript (vanilla), responsywny układ |
| Bilety | `reportlab` (PDF), `qrcode` + `Pillow` (kody QR) |
| Integracje | `requests` — opcjonalny import metadanych i zwiastunów z TMDb (klucz API w `.env`) |
| E-maile | Backend konsolowy (domyślnie), konfigurowalny przez zmienne środowiskowe |
| Język / strefa | Polski (`pl`), `Europe/Warsaw` |

Zależności: [`project/requirements.txt`](project/requirements.txt).

---

## Architektura

```mermaid
flowchart TB
    U["👤 Klient / Menedżer / Obsługa<br/>(przeglądarka)"] --> URL["config/urls.py<br/>routing"]

    subgraph DJ["Aplikacja Django"]
        URL --> V["Widoki<br/>accounts/views.py · features.py · commerce.py"]
        URL --> ADM["Django Admin<br/>(tylko właściciel)"]
        V --> T["Szablony HTML<br/>templates/"]
        T --> ST["Zasoby statyczne<br/>CSS · JS · SVG · zdjęcia"]

        subgraph MOD["Moduły domenowe (accounts/)"]
            SH["seat_holds.py<br/>czasowa blokada miejsc"]
            SCH["schedule.py<br/>kolizje seansów"]
            COM["commerce.py<br/>kasa, vouchery, punkty"]
            PRO["promotions.py<br/>kody rabatowe"]
            REF["refunds.py<br/>anulacje i zwroty"]
            PDF["tickets_pdf.py<br/>PDF + QR"]
            NOT["notifications.py<br/>centrum powiadomień"]
            SUP["support_center.py<br/>zgłoszenia klientów"]
            STF["staff_portal.py<br/>panel obsługi + kontrola QR"]
            MGR["management_dashboard.py<br/>management_reports.py<br/>KPI i eksporty CSV"]
        end
        V --> MOD
        ADM --> MOD
    end

    MOD --> ORM["Django ORM"]
    ORM --> DB[("SQLite<br/>db.sqlite3")]
    MOD -. opcjonalnie .-> TMDB["TMDb API<br/>metadane i zwiastuny"]
    MOD -. e-mail .-> MAIL["Backend e-mail<br/>(konsola)"]
```

Trzy aplikacje Django: **`accounts`** (główna logika portalu), **`movies`** i **`reservations`** (starszy, równoległy zestaw modeli zachowany ze względu na migracje) oraz **`config`** (ustawienia i routing).

---

## Co zostało zrobione

### Strona klienta
- **Repertuar, premiery, katalog filmów** z wyszukiwaniem, filtrami (gatunek, data) i kartami filmów: opis, obsada, reżyser, plakat, zwiastun.
- **Interakcje z filmami** (ulubione / do obejrzenia) i **profil użytkownika**.
- **Rejestracja, logowanie i wylogowanie** na bazie `django.contrib.auth`.
- **Wybór miejsc na interaktywnej mapie sali** (5 sal, łącznie 1860 miejsc w danych demo) z czasową blokadą miejsc na czas zakupu.
- **Zamówienie wieloetapowe:** seans → miejsca → typy biletów (normalny / ulgowy / VIP) → **dodatki z baru i merchu** (liczniki −/+, limity zgodne z magazynem) → płatność DEMO.
- **Bilety PDF z kodem QR** — osobno „Pobierz” i „Drukuj”, historia zakupów, strona biletu.
- **Anulacje i zwroty** (DEMO) z historią zwrotów.
- **KinoMania+** — program lojalnościowy: punkty, poziomy, vouchery, wymiana 100 punktów na voucher (operacja atomowa), historia nagród.
- **Promocje** — kody rabatowe procentowe i kwotowe z datami obowiązywania i limitami użyć.
- **Powiadomienia** (zakup, zwrot, odpowiedź obsługi) z ustawieniami i oznaczaniem jako przeczytane; **przypomnienia** o seansach.
- **Newsletter, formularz kontaktowy, strony informacyjne** (regulamin, cennik, o nas).

### Panel obsługi (`/obsluga/`)
- Wyszukiwanie rezerwacji, zajętość seansów.
- **Kontrola biletów po kodzie QR** z jednorazową weryfikacją wejścia i rejestrem wejść.
- Obsługa zgłoszeń klientów (**centrum wsparcia** — zgłoszenie, wątek odpowiedzi, statusy).

### Panel menedżera (`/menedzer/`)
- KPI: sprzedaż, saldo, średnia wartość zamówienia, liczba klientów, statystyki sal, alerty niskiego stanu magazynowego, historia zwrotów.
- Analiza **obłożenia** i planowanie repertuaru, **inteligentny harmonogram** (kontrola kolizji wg czasu trwania filmu + 20-minutowa przerwa techniczna).
- **Eksporty CSV** (UTF-8 z BOM, separator `;`): sprzedaż dzienna, transakcje, zwroty, repertuar, obłożenie, asortyment.
- Dostęp ograniczony do konta właściciela (`accounts/owner_access.py`) — dotyczy także Django Admin.

### Jakość i narzędzia
- **145 testów automatycznych** (jednostkowych i integracyjnych) obejmujących modele, rezerwacje, blokady miejsc, zwroty, promocje, powiadomienia, panele, raporty i bezpieczeństwo dostępu.
- Polecenie **`audyt_kinomania`** — kontrola spójności danych (m.in. rezerwacje vs. zajęcia miejsc).
- Polskojęzyczny **Django Admin** (nazwy modeli i sekcji), walidacja konfliktów seansów w formularzu admina.
- Konfiguracja przez zmienne środowiskowe (`.env.example`), bez sekretów w repozytorium.

---

## Ścieżka klienta

```mermaid
flowchart LR
    A["🏠 Strona główna"] --> B["🎞️ Repertuar / katalog"]
    B --> C["📄 Karta filmu"]
    C --> D["🕒 Wybór seansu"]
    D --> E["💺 Wybór miejsc<br/>(blokada czasowa)"]
    E --> F["🎟️ Typ biletu<br/>normalny · ulgowy · VIP"]
    F --> G["🍿 Dodatki<br/>bar i merch"]
    G --> H["💳 Płatność DEMO<br/>kod rabatowy · voucher · punkty"]
    H --> I["📲 Bilet PDF + QR"]
    I --> J["👤 Historia konta<br/>zwroty · punkty KinoMania+"]
    I --> K["🛂 Kontrola QR<br/>przy wejściu (obsługa)"]
```

---

## Model danych

Najważniejsze encje z aplikacji `accounts` (pełna lista: [`project/accounts/models.py`](project/accounts/models.py)).

```mermaid
erDiagram
    USER ||--o{ REZERWACJA : sklada
    USER ||--o| LOYALTYWALLET : posiada
    FILM }o--o{ GATUNEK : "ma gatunki"
    FILM }o--o{ AKTOR : obsada
    FILM }o--|| REZYSER : rezyseria
    FILM ||--o| FILMEXTRA : "metadane TMDb"
    FILM ||--o{ SEANS : "jest grany w"
    SALA ||--o{ SEANS : gospodaruje
    SALA ||--o{ MIEJSCE : "ma miejsca"
    SEANS ||--o{ REZERWACJA : dotyczy
    REZERWACJA ||--o{ REZERWOWANEMIEJSCE : "zajmuje"
    MIEJSCE ||--o{ REZERWOWANEMIEJSCE : "jest zajete"
    SEANS ||--o{ SEATCLAIM : "blokada miejsc"
    MIEJSCE ||--o{ SEATCLAIM : "unikalna per seans"
    REZERWACJA ||--o| PAYMENT : "oplacona przez"
    REZERWACJA ||--o{ ORDERITEM : "dodatki"
    SHOPPRODUCT ||--o{ ORDERITEM : "produkt"
    REZERWACJA ||--o| BOOKINGREFUND : "zwrot"
    REZERWACJA ||--o{ TICKETENTRY : "wejscie QR"
    PROMOTION ||--o{ PROMOTIONREDEMPTION : "uzycia"
    USER ||--o{ VOUCHER : "wykorzystuje vouchery"
```

---

## Bezpieczeństwo i spójność rezerwacji

- **Brak podwójnej rezerwacji:** model `SeatClaim` ma `UniqueConstraint(seans, miejsce)` — baza danych fizycznie uniemożliwia sprzedaż tego samego miejsca dwa razy na jeden seans.
- **Czasowe blokady miejsc** (`seat_holds.py`) wygasają automatycznie; polecenie `zwolnij_wygasle_miejsca` zwalnia zaległe.
- **Operacje transakcyjne** (`transaction.atomic`) przy zakupie, wymianie punktów i zwrotach.
- **Kontrola dostępu:** `@login_required` na widokach użytkownika; panele menedżera i admina dostępne tylko dla konta właściciela; weryfikacja QR jest jednorazowa.
- **Optymalizacja zapytań:** `select_related` / `prefetch_related` w repertuarze.
- **Konfiguracja sekretów** wyłącznie przez zmienne środowiskowe.

---

## Instrukcja uruchomienia

Wymagania: **Python 3.12+** i **git**. Poniższe polecenia dla Windows / PowerShell (na Linux/macOS: `python3 -m venv .venv` i `source .venv/bin/activate`).

```powershell
# 1. Pobierz repozytorium i wejdź do katalogu projektu
git clone <adres-tego-repozytorium>
cd <nazwa-repozytorium>\project

# 2. Środowisko wirtualne i zależności
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 3. (opcjonalnie) konfiguracja środowiska
Copy-Item .env.example .env      # wartości można ustawić też jako zmienne środowiskowe

# 4. Baza danych: migracje + dane demonstracyjne (40 filmów, 5 sal, produkty baru i merchu)
python manage.py migrate
python manage.py loaddata fixtures/demo_data.json

# 5. Wygeneruj seanse na najbliższe 14 dni
python manage.py generuj_seanse

# 6. Uruchom serwer
python manage.py runserver
```

Aplikacja: **http://127.0.0.1:8000/**

### Konta
- **Klient:** załóż konto przez stronę rejestracji (`/accounts/register/`).
- **Menedżer / właściciel:** uprawnienia ma wyłącznie konto o nazwie `romek`. Zarejestruj je normalnie, a następnie nadaj uprawnienia:

  ```powershell
  python manage.py aktywuj_wlasciciela --confirm
  ```

  Wtedy dostępne są **http://127.0.0.1:8000/menedzer/** (raporty, CSV) i **http://127.0.0.1:8000/admin/**.

### Zmienne środowiskowe (`.env.example`)

| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DJANGO_SECRET_KEY` | klucz sesji (**ustaw własny poza lokalnym demo**) | wartość deweloperska |
| `DJANGO_DEBUG` | tryb debugowania (`1` / `0`) | `1` |
| `DJANGO_ALLOWED_HOSTS` | dozwolone hosty, rozdzielone przecinkami | `localhost,127.0.0.1` |
| `TMDB_API_KEY` | opcjonalny klucz TMDb do importu metadanych | puste |
| `KINOMANIA_EMAIL_BACKEND` | backend e-mail | konsola |

> Serwer `runserver` służy wyłącznie do lokalnej prezentacji. E-maile trafiają do konsoli, a płatności są symulowane.

---

## Testy

```powershell
python manage.py check
python manage.py test            # 145 testów
python manage.py audyt_kinomania # audyt spójności danych
```

Stan sprawdzony przy przygotowaniu tego repozytorium (Python 3.12, Django 6.1): `check` — bez błędów, **145 testów — OK**.

---

## Polecenia zarządzania

| Polecenie | Działanie |
|---|---|
| `generuj_seanse [--dni N] [--na-sucho]` | generuje seanse na kolejne dni (tryb próbny: `--na-sucho`) |
| `seed_kinomania` | uzupełnia repertuar seansami (idempotentnie, bez kasowania danych) |
| `import_tmdb` | import filmów z TMDb (wymaga `TMDB_API_KEY`) |
| `uzupelnij_metadane_tmdb`, `uzupelnij_zwiastuny` | uzupełnianie opisów, obsady i zwiastunów z TMDb |
| `wyslij_przypomnienia` | wysyła przypomnienia o nadchodzących seansach |
| `zwolnij_wygasle_miejsca` | zwalnia wygasłe blokady miejsc |
| `aktywuj_wlasciciela --confirm` | nadaje uprawnienia właściciela kontu `romek` |
| `audyt_kinomania` | kontrola spójności danych |

---

## Struktura repozytorium

```text
.
├── README.md                  ← jedyny plik dokumentacji
└── project/
    ├── manage.py
    ├── requirements.txt
    ├── .env.example
    ├── config/                ustawienia, routing, WSGI/ASGI
    ├── accounts/              główna logika portalu (modele, widoki, kasa, bilety,
    │   ├── management/commands/   powiadomienia, wsparcie, panele) + testy
    │   └── migrations/
    ├── movies/                starszy zestaw modeli: katalog filmów, seanse, premiery
    ├── reservations/          starszy zestaw modeli rezerwacji
    ├── templates/             szablony HTML (portal, rejestracja, panele)
    ├── static/                CSS, JS, logo SVG, zdjęcia, ilustracje produktów
    ├── media/                 plakaty i tła
    └── fixtures/demo_data.json  dane demonstracyjne
```

---

## Znane ograniczenia

- **Płatności są symulowane**; brak integracji z operatorem płatności i księgowością.
- **Brak audytu bezpieczeństwa i wdrożenia produkcyjnego** (HTTPS, hosting, hardening).
- **Rola właściciela jest przypisana do konta o nazwie `romek`** — to nie jest uniwersalny system ról dla wielu placówek.
- **Dwa zestawy modeli** (`accounts` oraz `movies` / `reservations`) — pozostałość po wcześniejszych wydaniach; główny portal korzysta z `accounts`. Usunięcie drugiego zestawu wymaga analizy migracji.
- **Rozbieżność migracji:** `python manage.py makemigrations --check --dry-run` zgłasza drobne zmiany typu pola `id` (zgodność z `DEFAULT_AUTO_FIELD`) i pola `kind` powiadomień. Nie wpływa to na działanie ani testy, ale migracji nie należy generować automatycznie bez przeglądu.
- Zdjęcia wnętrz kina to wizualizacje koncepcyjne; przed publicznym użyciem należy sprawdzić licencje zasobów i treści.
- Responsywność na fizycznych urządzeniach mobilnych i integracja z prawdziwym kluczem TMDb nie były weryfikowane w tym repozytorium.

---

## Historia rozwoju

Projekt rozwijano w małych, opisanych etapach. Skrót najważniejszych kamieni milowych:

| Wersje | Zakres |
|---|---|
| 2 – 9 | Podstawy portalu, styl *Matrix Digital*, rezerwacje, kasa |
| 10 – 13 | Premium: przebudowa strony głównej, zwiastuny YouTube, import z TMDb |
| 14 – 35 | Bilety PDF z QR, e-bilet premium, nowa kasa, baner i układ, bar i merch |
| 36 – 38 | Logo SVG i ilustracje produktów, testy egzaminacyjne, audyt zgodności, integracja Django Admin z portalem |
| 39.x | Zwroty, panel obsługi z kontrolą QR, panel zarządzania, inteligentny harmonogram, centrum wsparcia, powiadomienia, raporty CSV, panel właściciela |
| 40 – 41 | Promocje i kody rabatowe, program lojalnościowy, wymiana punktów na vouchery, liczniki dodatków |
| 42.x | Przypomnienia o seansach, nowy wygląd (*Visual Experience*), galeria kina, panel *Cinema Management PRO* |
| 43.x | Wydanie końcowe: porządki w konfiguracji, testy odbioru, polskie nazwy w panelu admina |
