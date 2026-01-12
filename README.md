#  Synthetic Image Detector

System  do automatycznej detekcji obrazów wygenerowanych przez AI. Projekt składa się z wielousługowego backendu (FastAPI + Workers) oraz nowoczesnego frontendu (Vue.js 3).

---

##  Instrukcja Uruchomienia

### 1. Przygotowanie Wag Modelu
Aplikacja wymaga wag modelu do poprawnego działania.
* Stwórz folder: backend/storage/
* Umieść tam pliki wymagane dla zdefiniownaych w manfiestach modeli

### 2. Uruchomienie Backend (Docker)
W głównym katalogu projektu uruchom cały stos technologiczny:

docker compose up -d --build

Po tej komendzie wystartują:
- API (port 8000)
- Workers (procesy tła)
- Assets Service (port 8001)
- Redis oraz MongoDB

### 3. Uruchomienie Frontend (npm)
Otwórz nowy terminal, przejdź do katalogu frontendu i uruchom go lokalnie:

cd frontend
npm install
npm run dev

Aplikacja będzie dostępna pod adresem: http://localhost:5173

---

## ⚙️ Porty i Usługi

| Usługa            | Adres / Port           | Opis                            |
| :---              | :---                   | :---                            |
| Frontend          | http://localhost:5173  | Interfejs Vue.js (Vite)         |
| Backend API       | http://localhost:8000  | Dokumentacja Swagger: /docs     |
| Assets Service    | http://localhost:8001  | Serwer plików i wyników         |
| MongoDB           | 27017                  | Baza danych metadanych          |
| Redis             | 6379                   | Broker zadań                    |

---

## 🛠️ Komendy Zarządzania

* Podgląd logów na żywo:
  docker compose logs -f

* Zatrzymanie aplikacji:
  docker compose stop

* Pełny reset (czyszczenie baz i wolumenów):
  docker compose down -v

* Aktualizacja po zmianie kodu:
  docker compose up -d --build
