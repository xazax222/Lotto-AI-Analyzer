# Stan projektu — 2026-12-10

Wersja bazowa: 1.0. Kod źródłowy, zasoby interfejsu i testy są w repozytorium na gałęzi main.

## Weryfikacja
- Raport wydania TEST-REPORT.md opisuje 10 zaliczonych testów podstawowych oraz próby opcjonalnych modeli ML na danych syntetycznych.
- GitHub Actions: dodano macierz Ubuntu/Windows oraz Python 3.11/3.12; wynik pierwszego przebiegu należy sprawdzić w zakładce Actions.
- Pełne pobranie i weryfikacja rzeczywistego archiwum Lotto nie zostały dotąd potwierdzone.
- Nie wykonano pełnego testu startu na fizycznym Windowsie, Mint ani Bazzite.
- Nie potwierdzono żadnej przewagi predykcyjnej na danych rzeczywistych.

## Następny krok
Sprawdzić wynik CI, uruchomić aplikację lokalnie, zaimportować i zweryfikować pełne archiwum. Potem zaplanować test chronologiczny zgodnie z ROADMAP.md.

## Higiena repozytorium
W początkowym imporcie wykryto śledzone pliki opencode.json, opencode.json.bak i pliki __pycache__. .gitignore obejmuje te ścieżki, ale nie usuwa już śledzonych plików. W konfiguracjach nie wykryto nazw pól sugerujących zapisane klucze lub hasła; jest lokalny adres Ollama. Zalecane usunięcie tych plików wyłącznie z indeksu Git na komputerze użytkownika, z zachowaniem lokalnych kopii. Nie zmieniano historii Git.
