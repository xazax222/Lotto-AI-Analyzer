# Lotto AI Analyzer 1.3

Lokalne laboratorium statystyczne Lotto / dawnego Dużego Lotka (6 z 49). Program nie zawiera funkcji zawierania zakładów, nie korzysta z płatnych API ani nie wymaga Ollamy. Modele obliczane są na CPU. Wersja podstawowa używa NumPy i SciPy; dodatkowe modele ML są opcjonalne.

## Windows (najprościej)

1. Rozpakuj cały katalog ZIP, np. do `C:\Projects\LottoAI`.
2. Zainstaluj Python 3.11–3.13 (jeśli nie masz). W instalatorze zaznacz dodanie Pythona do PATH.
3. Uruchom `START-WINDOWS.bat`. Przy pierwszym uruchomieniu skrypt tworzy `.venv` i instaluje NumPy oraz SciPy. Potrzebny jest Internet.
4. Aplikacja otworzy się w przeglądarce pod `http://127.0.0.1:8765`. Jeśli nie, wpisz adres ręcznie. Okno terminala musi pozostać otwarte.
5. Kliknij **Pobierz / zaktualizuj archiwum**. Po pobraniu wybierz **Modele i testy → Uruchom test**.
6. Zakończenie: Ctrl+C w terminalu (lub zamknięcie terminala).

Alternatywnie w PowerShell, po rozpakowaniu:

```powershell
cd C:\Projects\LottoAI
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Nie trzeba aktywować środowiska wirtualnego, więc skrypt nie wymaga zmiany polityki wykonywania skryptów PowerShell.

## Linux (Mint / Bazzite)

W terminalu przejdź do katalogu projektu i uruchom `bash START-LINUX.sh`. Potrzebujesz Pythona 3.11–3.13 z modułem `venv`. W Mint, jeśli brakuje `venv`, doinstaluj `python3-venv`. Na Bazzite można użyć istniejącego Pythona lub środowiska Distrobox; nie ma potrzeby modyfikować niezmiennej warstwy systemowej. Start na tych dystrybucjach nie został sprawdzony fizycznie. Port można zmienić: `bash START-LINUX.sh --port 8766`.

## Dane

- Źródło: https://www.mbnet.com.pl/bazy-losowan (niezależny serwis, licencja CC0).
- TXT: https://www.mbnet.com.pl/dl.txt
- CSV: https://www.mbnet.com.pl/bazy/lotto.csv
- Według wykazu MBNet 10.12.2026 baza zawierała 7 441 losowań od 27.01.1957 do 08.12.2026. Aplikacja pobiera aktualny stan, a nie stały zrzut z grudnia 2026.
- Oficjalne wyniki: https://www.lotto.pl/ ; oficjalne API: https://developers.lotto.pl/ (wymaga uzyskania klucza).
- W tym wydaniu nie ma wbudowanej bazy rzeczywistych losowań. Jeśli pobieranie w aplikacji nie działa, otwórz URL TXT w przeglądarce, zapisz plik i wybierz **Import TXT / CSV**. Można też pobrać go w PowerShell: `Invoke-WebRequest https://www.mbnet.com.pl/dl.txt -OutFile lotto.txt`.
- Aplikacja sprawdza poprawność dat, unikatowość numerów losowań i 6 różnych liczb 1–49; dla automatycznego pobrania sprawdza również kompletność numeracji od pierwszego losowania. Weryfikacja formatu nie dowodzi autentyczności danych. Porównuj z oficjalnym archiwum.
- Baza zapisywana w `data/lotto.csv` i `data/source.json`; ponowne pobranie zastępuje ją pełnym aktualnym archiwum. Import ręczny również zastępuje bazę, więc przed nim użyj eksportu CSV, jeśli chcesz zachować kopię. Dane demonstracyjne pozostają wyłącznie w pamięci i nie zastępują zapisanej bazy.
- Po zmianie danych poprzedni wynik analizy jest czyszczony. Eksport raportu JSON zapisuje statystyki, wynik testu, zakresy, ziarno i SHA-256 bazy. Raport nie jest automatycznie zapisywany po zamknięciu programu.

## Funkcje

- Częstotliwości 1–49: cała historia, 10/50/100/200/500 ostatnich losowań; odchylenia, odstępy; najczęstsze pary; roczne częstości; parzystość i liczba powtórzeń względem poprzedniego losowania.
- Modele podstawowe: losowy (kontrola), Bayes (wygładzona częstość całej historii), częstość 50 i 200, trend 50/200, zależności między kolejnymi losowaniami, model czasu od ostatniego wystąpienia.
- Modele opcjonalne: Random Forest, XGBoost, LSTM. Uczą się na wcześniejszych losowaniach, nie na przyszłych. RF/XGB wykorzystują 10 cech liczby; LSTM analizuje 12 ostatnich wektorów losowań. Modele ML są ponownie trenowane co 250 losowań na maksymalnie 2500 wcześniejszych obserwacjach (po okresie rozgrzewki).
- Chronologiczna walidacja i test kroczący (domyślnie po 500 losowań), dokładny rozkład hipergeometryczny, Monte Carlo 10 000 prób. Ranking modelu wybierany na walidacji, niezależny blok testowy służy wyłącznie do oceny.
- Eksperymentalne typowanie sześciu liczb o najwyższej ocenie wybranego modelu. To NIE jest estymacja prawdopodobieństwa konkretnej kombinacji. Jeżeli nie ma dowodów na odchylenie od losowości, nie ma podstaw traktowania tego zestawu jako lepszego od losowego.

## Dodatkowe modele ML

Po pierwszym uruchomieniu, zamknij aplikację i uruchom `INSTALL-ML-WINDOWS.bat` albo:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
```

LSTM wymaga dodatkowo PyTorch. Zalecana wersja CPU (nie wymaga karty NVIDIA):

```powershell
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

Linux: zamień ścieżkę interpretera na `.venv/bin/python`. Pakiety opcjonalne mogą zajmować więcej miejsca; nie instalują się automatycznie. Jeśli biblioteki nie ma lub model zwróci błąd, aplikacja raportuje błąd i kontynuuje analizę pozostałych modeli. Włącz modele dodatkowe w zakładce **Modele i testy**. Przy domyślnych blokach 500+500 ML zwykle trwa dłużej niż statystyka; zależy od CPU.

## Interpretacja wyników

- Średnia trafień pod hipotezą uczciwych niezależnych losowań: `36/49 = 0,7346938776`.
- Szansa pojedynczej ustalonej kombinacji: `1/13 983 816`.
- Wybrany model otrzyma etykietę „wstępny sygnał”, tylko jeśli średnia walidacji i testu przekraczają 36/49 oraz jednostronne p testu jest mniejsze niż 0,05. To próg eksploracyjny, nie dowód realnej przewagi. Nawet przy losowych danych mogą pojawiać się takie sygnały, zwłaszcza gdy powtarza się testy lub zmienia ustawienia. W raporcie p dla pozostałych modeli ma wyłącznie charakter opisowy. Przed wnioskiem o przewadze trzeba zaplanować osobny, przyszły test, którego wyników nie używano do wyboru ustawień.
- Zależności i pary są analizą historyczną. Brak danych o konkretnych maszynach, zestawach kul i zmianach zasad: roczne zestawienia nie pozwalają przypisać ewentualnego odchylenia do mechanizmu fizycznego.

## Testy

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Testy sprawdzają import, rozkład teoretyczny, zgodność chronologii, brak wycieku przyszłości, zachowanie na losowych danych i wykrycie sztucznej tendencyjności. Przycisk **Dane demonstracyjne** generuje 7 441 syntetycznych losowań w pamięci (nie są to dane Lotto). Można też uruchomić `app.py --demo`. Wersja nie zawiera płatnych usług ani połączeń z modelem językowym. Serwer wiąże tylko adres 127.0.0.1, a operacje POST wymagają lokalnego tokenu; nie wystawiaj portu w Internecie.

## Dla lokalnego agenta AI

Kod jest kompletny i nie wymaga generowania przez OpenCode. Jeśli chcesz dalej rozwijać projekt, dołączony `AGENTS.md` zawiera instrukcję dla lokalnego agenta. Uruchom go z katalogu projektu, np.:

```powershell
opencode.cmd run --standalone --agent build --model ollama/packcad-gpt:20b "Read AGENTS.md and README.md. Run tests and inspect the app. Do not change the statistical null model or fabricate historical results. Report failures before making changes."
```

## Stan weryfikacji

Zobacz `TEST-REPORT.md`. Program jest dostarczany jako kod źródłowy i skrypt startowy, nie skompilowany EXE. Nie wykonano testu na fizycznym Windowsie ani nie pobrano kompletnego archiwum w środowisku testowym z powodu ograniczeń sieciowych.


## Windows x64 — wersja portable 1.1

W zakładce [Actions](https://github.com/xazax222/Lotto-AI-Analyzer/actions) wybierz zakończony pomyślnie workflow **Windows Portable** i pobierz artefakt **standard** (RF i XGBoost) lub **full** (także LSTM na CPU). Rozpakuj cały ZIP w zapisywalnym katalogu. Uruchom LottoAIAnalyzer.exe; nie przenoś samego EXE bez katalogu _internal. Python i Ollama nie są potrzebne. Aplikacja używa lokalnej przeglądarki, a baza i raporty pozostają w katalogu data obok EXE. Pobieranie archiwum wymaga Internetu, import działa offline. EXE nie jest podpisany cyfrowo.

Lokalne budowanie wymaga Windows x64 i Pythona 3.11: BUILD-PORTABLE-WINDOWS.bat standard lub BUILD-PORTABLE-WINDOWS.bat full. Skrypt tworzy osobny venv, uruchamia testy, buduje pakiet i testuje zamrożony EXE. Wynik: dist/standard/LottoAIAnalyzer lub dist/full/LottoAIAnalyzer.

## Analiza 1.1 bez przeglądarki

W zakładce Modele i testy przycisk **Aktualizuj archiwum i testuj** pobiera dane i wykonuje chronologiczną walidację, trening oraz test w jednym zadaniu. Wybrane modele są trenowane ponownie co 250 losowań. Raport rzeczywistych danych zapisuje się w data/last-report.json; dane DEMO nie nadpisują tego pliku. Dodano czas poszczególnych modeli i całej analizy, audyt pochodzenia i numeracji, parametry eksperymentu oraz opisową korektę Holm dla p wszystkich testowanych modeli poza kontrolą losową. Korekta nie uwzględnia powtórzeń analiz na tych samych danych ani strojenia. Nie stanowi potwierdzenia przewagi.

Przykład CLI z rzeczywistym archiwum:

    python app.py --research --download --models all --strict-models --validation 500 --holdout 500 --seed 41 --report reports/research.json

W wersji portable zastąp python app.py przez .\LottoAIAnalyzer.exe. Dla ręcznego źródła zastąp --download przez --archive-file lotto.txt. Wersja standard obsługuje --models ml; full obsługuje --models all. Opcja --demo jest jawnie syntetyczna; dla niej ustaw --validation 50 --holdout 50. Brak danych lub błąd pobierania nie uruchamia DEMO automatycznie. Osobny workflow **Historical Research** próbuje pobrać i przeanalizować rzeczywiste archiwum; nie publikuje surowej bazy, tylko raport. Źródło MBNet jest nieoficjalne; kompletność numeracji nie zastępuje niezależnego porównania z Totalizatorem.


## Kopia publicznego archiwum do pracy offline

Workflow Windows Portable najpierw pobiera i waliduje publiczną bazę MBNet (CC0) na runnerze Ubuntu. Publikuje osobny artefakt **Lotto-public-archive** z plikami lotto.csv, source.json oraz ARCHIVE-INFO.txt. Możesz pobrać go nawet przed zakończeniem budowania EXE i zaimportować lotto.csv w dotychczasowej aplikacji. Gotowe paczki GitHub portable zawierają tę samą bazę w katalogu data; test uruchomienia sprawdza jej automatyczne wczytanie bez pobierania. Data ostatniego losowania i SHA-256 są jawne. Nie oznacza to niezależnego potwierdzenia wyników przez Totalizator. Jeżeli MBNet jest niedostępny, aktualizacja może nadal nie działać; istniejąca lokalna baza nie jest usuwana. Nie wyłączaj zabezpieczeń sieciowych ani weryfikacji TLS. Lokalna kompilacja bez GitHub Actions nadal może nie zawierać archiwum.


## Multi-Seed Benchmark (1.2)

W zakładce **Modele i testy** ustaw walidację, test, ziarno początkowe i modele.
Następnie wybierz **5, 10, 20 lub 50** ziaren i kliknij Uruchom Multi-Seed.
Ziarna są ustalone z góry: dla 41 i 5 prób to 41–45; większa liczba prób zachowuje
ten sam początek sekwencji. Podział danych, modele i pozostałe parametry są stałe.
Każdy przebieg trenuje modele zgodnie z dotychczasowym protokołem.
Wszystkie próby wykonują się sekwencyjnie; rozpocznij od 5, szczególnie z LSTM.
Tabela pokazuje średnią walidacji i testu, minimum/maksimum i populacyjne odchylenie
standardowe średniej testowej między ziarnami, liczbę przekroczeń 36/49, liczbę
wyborów modelu na walidacji, liczbę poprawnie wykonanych prób i średni czas modelu.
Nie ma automatycznego wyboru najlepszego ziarna. Brak wyniku modelu nie jest zerem.
Powtórzenia wykorzystują te same losowania, więc nie są niezależnymi testami i
nie zwiększają liczby niezależnych obserwacji. Nie agregujemy wartości p ani trafień
w jeden test istotności. Benchmark to opisowa analiza wrażliwości, nie dowód przewagi.

Eksport JSON zawiera osobny audyt wszystkich ziaren. Raport danych rzeczywistych
zapisuje się w data/last-benchmark.json; DEMO go nie nadpisuje. Wynik zwykłego
testu pozostaje dostępny niezależnie. Po zmianie bazy wyniki w interfejsie są
czyszczone. Raporty zapisane na dysku pozostają dostępne do samodzielnego odczytu.

CLI z istniejącą bazą portable (przykład; pełna wersja):
    .\LottoAIAnalyzer.exe --research --archive-file data/lotto.csv --models all --validation 2000 --holdout 1000 --seed 41 --seed-count 5 --strict-models

Podaj --report, jeśli chcesz zapisać osobną kopię. W standardowym pakiecie wybierz
--models ml, jeśli potrzebujesz RF i XGBoost bez LSTM.

## Gra systemowa (1.3)

Nowa zakładka **Gra systemowa** obejmuje pełne systemy 7–12 liczb. Kalkulator bez danych historycznych pokazuje wszystkie C(k,6) kombinacje, koszt pojedynczego losowania (5 zł za prosty zakład, z Plusem 6 zł, wg https://www.lotto.pl/faq na 10.12.2026), dokładne prawdopodobieństwa liczby trafień i liczbę zakładów prostych wygrywających poszczególne stopnie. Wartości kosztów nie są historycznymi cenami, a Plus uwzględniono tylko w kalkulatorze kosztu.

Osobny test historyczny porównuje modele na tym samym rozmiarze systemu: każde typowanie używa wyłącznie wcześniejszych wyników i wybiera k liczb. Średnia odniesienia to 6*k/49, a rozkład trafień jest hipergeometryczny. Wyboru modelu dokonuje wyłącznie walidacja; nie test końcowy. Raport pokazuje liczby trafionych kombinacji, a nie zysk. Kombinacje są zależne, nie wolno traktować ich jako niezależnych prób. Eksperymentalne zestawy modeli nie są bardziej prawdopodobne bez niezależnej replikacji. Analiza dotyczy Lotto, bez wyników Plusa. Raport JSON zapisuje się niezależnie w data/last-system-report.json dla danych niesyntetycznych. Tryb DEMO jest oznaczony globalnym banerem. Nie dodano zawierania zakładów, połączeń z kontem, zakupów ani prognoz wypłat.
