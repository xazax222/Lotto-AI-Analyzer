# Weryfikacja wydania 1.0 — 10.12.2026

Środowisko testowe: Linux, Python 3.13.5, Chromium headless.

| Kontrola | Wynik |
|---|---|
| `python -m unittest discover -s tests -v` | 10/10 PASS |
| Import rzeczywistego formatu MBNet TXT (2 pierwsze publiczne wiersze jako fixture) i formatu CSV | PASS |
| Odrzucenie powtórzonych liczb, liczb spoza 1–49 i duplikatów losowań | PASS |
| Rozkład hipergeometryczny i średnia 36/49 | PASS |
| Tożsamość cech przy zmianie przyszłego fragmentu danych (brak wycieku) | PASS |
| Dane z kontrolowanym odchyleniem | PASS — wykryty sygnał |
| 1800 uczciwych syntetycznych losowań, seed 123 | PASS — brak sygnału przy zadanym teście |
| Random Forest / XGBoost / LSTM | PASS — wszystkie 3 uruchomione na 500 syntetycznych losowaniach, 50+50 |
| Lokalny HTTP: start, statystyki, test 500+500 na 7441 syntetycznych losowaniach, eksport CSV i JSON, token POST | PASS |
| Składnia JavaScript i Python | PASS |
| Widok przeglądarkowy: tablice 49 liczb i 7 modeli, 6 liczb, wykresy, przełączanie zakładek | PASS w Chromium offline z symulowanymi odpowiedziami API |
| Pełny test przeglądarki przez lokalny adres HTTP | NIE WYKONANO — Chromium środowiska blokuje localhost. Serwer sprawdzono niezależnie przez klienta HTTP. |
| Pobranie pełnego archiwum rzeczywistego | NIE WYKONANO — środowisko nie umożliwiło pobrania pliku (DNS/transfer). Format i adres zweryfikowano na stronie MBNet. |
| Uruchomienie skryptu BAT na Windows oraz na Mint/Bazzite | NIE WYKONANO — brak tych systemów testowych. |

## Ważna obserwacja na danych demonstracyjnych

Domyślny przykład 7441 sztucznych losowań (uczciwy generator, seed 123) daje dla modelu odstępów średnią testową 0,802 i jednostronne p około 0,0265. Ponieważ znamy mechanizm generowania, jest to przykład **fałszywego sygnału statystycznego**, a nie przewagi modelu. Interfejs oznacza to wprost w trybie DEMO. Nie zmieniano danych demonstracyjnych w celu sztucznego otrzymania oczekiwanego wyniku. Nie wyciągnięto wniosków o rzeczywistych losowaniach Lotto.
