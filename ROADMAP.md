# Lotto AI Analyzer — plan rozwoju

## 1.0 — wersja bazowa
- [x] Lokalny interfejs w przeglądarce, import TXT/CSV i aktualizacja archiwum.
- [x] Analiza rozkładu 6/49, siedem modeli bazowych i trzy opcjonalne modele ML.
- [x] Chronologiczna walidacja, test końcowy, eksport raportu i testy regresji.
- [x] Repozytorium GitHub, instrukcje dla agentów.
- [ ] Potwierdzenie zielonego CI na Windows i Ubuntu.
- [ ] Weryfikacja pełnego rzeczywistego archiwum z oficjalnymi wynikami i test startu na Windows.

## 1.1 — wiarygodność i odtwarzalność
- [ ] Raport pochodzenia danych, kompletności i sum kontrolnych.
- [ ] Powtarzalny tryb analizy rzeczywistych danych bez interfejsu.
- [ ] Z góry ustalony podział czasowy i zamrożone ustawienia przed testem końcowym.
- [ ] Przedziały ufności, korekta wielokrotnych porównań i symulacje hipotezy zerowej.
- [ ] Opcjonalne testy ML oraz pomiar czasu obliczeń i zużycia pamięci.
- [ ] Test integracyjny lokalnego API, testy importu i eksportu.
- [ ] Wydanie 1.1 po przejściu testów oraz udokumentowaniu ograniczeń.

## Zasady
Badamy hipotezę o odchyleniach od uczciwego losowania, a nie obiecujemy wygranej. Dane demonstracyjne nie są rzeczywistą historią. Brak przewagi jest pełnoprawnym wynikiem eksperymentu. Nie wybieramy hiperparametrów na podstawie końcowego zbioru testowego; dodatkowa analiza ma charakter eksploracyjny. Nie dodajemy automatycznego zawierania zakładów, płatnych usług ani publikacji lokalnych danych.
