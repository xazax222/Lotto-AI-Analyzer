# Lotto AI Analyzer — plan rozwoju

## 1.0 — wersja bazowa
- [x] Lokalny interfejs w przeglądarce, import TXT/CSV i aktualizacja archiwum.
- [x] Analiza rozkładu 6/49, siedem modeli bazowych i trzy opcjonalne modele ML.
- [x] Chronologiczna walidacja, test końcowy, eksport raportu i testy regresji.
- [x] Repozytorium GitHub, instrukcje dla agentów.
- [x] Potwierdzenie zielonego CI wersji 1.0 na Windows i Ubuntu.
- [ ] Weryfikacja pełnego rzeczywistego archiwum z oficjalnymi wynikami i test startu na Windows.

## 1.1 — wiarygodność i odtwarzalność
- [x] Audyt pochodzenia danych, numeracji i sum kontrolnych (bez oficjalnej weryfikacji).
- [x] Powtarzalny tryb analizy bez interfejsu i automatyczny zapis raportu.
- [ ] Z góry ustalony podział czasowy i zamrożone ustawienia przed testem końcowym.
- [ ] Przedziały ufności, korekta wielokrotnych porównań i symulacje hipotezy zerowej.
- [ ] Opcjonalne testy ML oraz pomiar czasu obliczeń i zużycia pamięci.
- [ ] Test integracyjny lokalnego API, testy importu i eksportu.
- [ ] Wydanie 1.1 po przejściu testów oraz udokumentowaniu ograniczeń.

## Zasady
Badamy hipotezę o odchyleniach od uczciwego losowania, a nie obiecujemy wygranej. Dane demonstracyjne nie są rzeczywistą historią. Brak przewagi jest pełnoprawnym wynikiem eksperymentu. Nie wybieramy hiperparametrów na podstawie końcowego zbioru testowego; dodatkowa analiza ma charakter eksploracyjny. Nie dodajemy automatycznego zawierania zakładów, płatnych usług ani publikacji lokalnych danych.

- [x] Pipeline budowania dwóch wariantów Windows x64 portable i test zamrożonego EXE.
- [ ] Potwierdzenie przebiegów portable oraz pobrania artefaktów.
- [ ] Wynik analizy rzeczywistego archiwum i niezależna weryfikacja źródła.

## 1.2 — stabilność modeli
- [x] Multi-Seed Benchmark: 5/10/20/50 ziaren, statystyki opisowe, jawna lista błędów i osobny raport.
- [ ] Potwierdzenie CI, obu pakietów portable oraz testu nowego endpointu w zamrożonym EXE.

## 1.3 — pełne systemy
- [x] Kalkulator kombinatoryczny 7–12, bieżące ceny z podanym źródłem i rozkład trafień.
- [x] Osobny walk-forward modeli dla k liczb, osobny raport i globalne oznaczenie DEMO.
- [ ] Potwierdzenie nowych testów CI i obu paczek portable.
