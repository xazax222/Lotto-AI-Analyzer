# Stan projektu — 2026-12-10

Wersja 1.1.0 w przygotowaniu. Pierwsze CI wersji 1.0 zakończyło się sukcesem: https://github.com/xazax222/Lotto-AI-Analyzer/actions/runs/48501225535

## Zmiany 1.1
- Automatyczne pobranie danych i trening/test w jednym zadaniu oraz odtwarzalna analiza CLI.
- Audyt źródła, sumy SHA-256, numeracji, parametrów i wersji środowiska; czas modeli; opisowa korekta Holm.
- Automatyczny zapis raportu rzeczywistych danych, bez nadpisywania przez DEMO.
- Budowanie PyInstaller Windows x64 standard (RF/XGB) i full (RF/XGB/LSTM CPU); test zamrożonego programu i wszystkich wbudowanych modeli przed publikacją artefaktu.
- Osobny workflow Historical Research, który próbuje wykonać analizę rzeczywistego archiwum MBNet.

## Do potwierdzenia
Pierwsze CI 1.1 przeszło wszystkie 13 testów, a workflow Historical Research zakończył się sukcesem. Oba pierwsze buildy portable nie powiodły się z powodu ścieżki static interpretowanej względem katalogu spec. Poprawiono ścieżki na bezwzględne i dodano dwa testy regresji kompilacji. Kolejne CI przeszło 15 testów i oba warianty EXE skompilowały się pomyślnie. Test uruchomienia obu EXE wykrył UnicodeEncodeError przy wypisywaniu polskich znaków w strumieniu CP1252. Dodano konfigurację kodowania konsoli, dwa testy regresji oraz kontrolę rzeczywistego EXE z wymuszonym środowiskiem CP1252 i przechwyceniem wyjścia. Nie zmieniano kryteriów zaliczenia testów modeli. Wynik kolejnego CI i portable należy sprawdzić w Actions. Nie potwierdzono żadnej przewagi na rzeczywistych danych. Niezależne porównanie archiwum z oficjalnym źródłem, prospektywna replikacja i test na fizycznym komputerze użytkownika pozostają otwarte. EXE nie jest podpisany cyfrowo.

W początkowym imporcie są śledzone pliki opencode.json, kopia oraz __pycache__; nie usuwano ich, żeby nie nadpisać lokalnego środowiska użytkownika. Nie są elementem budowanego pakietu.

## Aktualizacja — archiwum offline
CI i oba buildy portable z poprawką kodowania zakończyły się sukcesem (przebieg 48506268649). Użytkownik zgłosił lokalny WinError 10054 podczas pobierania z MBNet. Dodano zadanie przygotowania publicznego archiwum, osobny artefakt CSV i dołączanie kopii do paczek portable; smoke test sprawdza uruchomienie z tą bazą. Nie publikujemy danych lokalnych użytkownika. Przyczyna zerwania połączenia nie jest ustalona; bezpośrednia aktualizacja nadal zależy od sieci i MBNet. Nowe przebiegi wymagają potwierdzenia.

## Wersja 1.2.0 — Multi-Seed
Przebiegi wersji z archiwum offline (48522261265 i 48522261266) zakończyły się sukcesem. Dodano powtarzalną analizę wrażliwości na ziarno w UI i CLI, statystyki opisowe, osobny raport oraz testy regresji i smoke test endpointu portable. Nie zmieniano modelu zerowego ani dotychczasowych oczekiwań testów. Wyniki CI i budowania 1.2 wymagają potwierdzenia. Wielokrotne użycie tego samego okresu nie jest niezależnym potwierdzeniem przewagi.

## Wersja 1.3.0
CI i oba buildy 1.2 zakończyły się sukcesem (48534324235, 48534322771). Dodano kalkulator pełnych systemów 7–12 oraz osobną analizę historyczną systemów, własne rozkłady teoretyczne, ceny wg oficjalnego FAQ z 10.12.2026, raport i globalny baner DEMO. Pięć nowych testów jednostkowych oraz rozszerzony smoke test zamrożonego programu; wynik nowego CI i portable wymaga potwierdzenia. Dotychczasowy silnik 6/49 i Multi-Seed pozostają bez zmian. Nie dodano automatycznego zawierania zakładów ani analizy zysku.
