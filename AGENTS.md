# Instrukcje dla lokalnego agenta AI

- Przeczytaj README.md, core.py, app.py, static/* i tests/test_core.py. Program jest gotową wersją 1.0, nie generuj go od zera.
- Uruchom `python -m unittest discover -s tests -v` w lokalnym venv. Nie zmieniaj oczekiwań testów tylko po to, aby uzyskać zielony wynik.
- Dane Lotto muszą mieć zweryfikowane źródło. Nie wymyślaj wyników historycznych. Dane syntetyczne oznaczaj jako DEMO.
- Nie dopuszczaj do wycieku informacji z przyszłości. Wybór modelu i hiperparametrów nie może być oparty na końcowym bloku testowym. Wszelkie dodatkowe eksperymenty oznacz jako eksploracyjne.
- Porównuj każdy model z uczciwym 6/49, średnia trafień 36/49. Nie obiecuj przewidywania zwycięskich liczb ani zwiększania szans bez niezależnej replikacji.
- Nie dodawaj integracji zawierania zakładów, automatycznych zakupów, płatnych API ani publikacji danych. Serwer ma pozostać tylko lokalny.
- Przed zmianą funkcji uzasadnij zakres; po zmianach uruchom testy regresji i uzupełnij dokumentację. Nie usuwaj istniejących danych użytkownika.

- Od wersji 1.1 research.py rozszerza wyniki o audyt, czas i korektę Holm. Utrzymuj istniejącą metodologię i oznaczenia DEMO. Przy zmianach wykonaj również testy w tests/test_research.py i test portable, jeśli pracujesz na Windows.

- Multi-Seed musi zachować identyczne dane i okna czasowe we wszystkich próbach. Raportuj nieudane próby i mianowniki. Nie wybieraj najlepszego ziarna na podstawie testu, nie łącz wartości p ani nie traktuj wielokrotnie użytych losowań jako niezależnych obserwacji. Zachowuj oddzielny raport i sprawdzaj testy test_benchmark.py.

- system_analysis.py: pełne systemy 7–12. Wzór C(k,6), hipergeometryczna liczba trafień, C(h,j)*C(k-h,6-j) kombinacji o j trafieniach. Nie traktuj kombinacji jako niezależnych prób. Porównuj modele przy stałym k; wybór tylko na walidacji. Aktualizując cenę podaj datę i oficjalne źródło. Nie dodawaj zakupów zakładów ani prognoz zysku.
