import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm13_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=13, t="Migracja od początku do końca", short="End-to-end", track="Po migracji",
intro="Ostatni moduł składa wszystko w jeden przebieg. Aplikacja zamówień z poprzednich modułów zbiera na Camundzie 7 dwa tysiące zamówień w różnych stanach, a potem przechodzi na Operaton i, z tej samej kopii, na CIB seven, z prawdziwymi czasami każdego kroku. Do tego sprawdzony plan wycofania, lista kontrolna całej migracji i odpowiedź na pytanie, kiedy fork przestaje wystarczać.",
lessons=[
("Plan dnia przełączenia", r"""
<p>Samo przełączenie trwa sekundy, ale wymaga tygodni przygotowań. Dobrze rozpisany plan dzieli pracę na etapy z jasnym warunkiem przejścia do następnego. Poniższy układ wynika z poprzednich modułów kursu:</p>
<table>
<thead><tr><th>Kiedy</th><th>Co</th><th>Warunek przejścia dalej</th></tr></thead>
<tbody>
<tr><td>Tygodnie przed</td><td>Camunda 7.24, Java 17+, Spring Boot w wersji forka (moduł 4); inwentaryzacja (moduł 3)</td><td>System działa na 7.24 w produkcji</td></tr>
<tr><td>Tygodnie przed</td><td>Recepta, ręczne poprawki, modele i konfiguracja (moduły 5 do 7)</td><td>Testy dają ten sam wynik co na Camundzie (moduł 11)</td></tr>
<tr><td>Dni przed</td><td>Próba generalna na kopii bazy produkcyjnej: skrypty, start, dokończenie instancji (moduły 8 i 9)</td><td>Zero incydentów, zmienne czytelne, czasy zmierzone</td></tr>
<tr><td>Dni przed</td><td>Workery, klienci, filtry logów, monitoring, Run z <code>--production</code> (moduły 10 i 12)</td><td>Każdy klient sprawdzony na forku</td></tr>
<tr><td>Dzień przełączenia</td><td>Zatrzymanie, kopia, skrypty, start forka, weryfikacja</td><td>Liczby instancji przed i po się zgadzają</td></tr>
<tr><td>Tydzień po</td><td>Obserwacja incydentów, timerów i workerów; plan wycofania w gotowości</td><td>Decyzja o usunięciu ścieżki powrotu</td></tr>
</tbody>
</table>
<p>Najważniejszy jest warunek próby generalnej. Wszystkie czasy i liczby w dniu przełączenia powinny być już znane z próby na kopii, tak żeby w produkcji nic nie było pierwsze.</p>
""" + frame('tip', 'Dobra praktyka', 'Jeden skrypt na cały dzień', r"""<p>Kroki dnia przełączenia warto zapisać jako jeden skrypt z pomiarem czasu każdego kroku, taki jak <code>phaseB.sh</code> w następnej lekcji. Ten sam skrypt uruchomiony w próbie generalnej i w produkcji daje porównywalne liczby i nie zostawia miejsca na pominięty krok.</p>""") + r"""
"""),
("Cały przebieg na dwóch tysiącach zamówień", r"""
<p>Aplikacja zamówień ma wszystko, co sprawiało kłopot w poprzednich modułach: delegat Java, zmienną serializowaną Javą, zadanie użytkownika z timerem, zadanie zewnętrzne z <code>asyncBefore</code> i workera w tej samej aplikacji. Najpierw Camunda 7.24 z wyłączonym workerem zbiera stan:</p>
""" + code('text', C['PHASE_A']) + r"""
<p>W bazie są trzy rodzaje trwających instancji: 666 czeka na akceptację z timerem, 666 czeka na wysyłkę jako zadanie zewnętrzne, a 668 zakończyło się odrzuceniem. Teraz przełączenie na Operaton, jednym skryptem:</p>
""" + code('text', C['SWITCH_OP']) + r"""
<p>Aplikacja była niedostępna około siedmiu sekund: zatrzymanie, kopia, skrypt i start. Worker forka dokończył wszystkie wysyłki zaczęte na Camundzie, zadania akceptacji z Camundy dały się zakończyć na forku, a nowe zamówienia przeszły tę samą drogę. Żadnego incydentu, ta sama wersja definicji, zmienne serializowane Javą odczytane bez problemu, bo klasa <code>shop.Order</code> nie zależy od pakietów silnika.</p>
<p>Ten sam stan przed przełączeniem, odtworzony z kopii, przeszedł też na CIB seven 3.0.0 z jego łańcuchem czterech skryptów:</p>
""" + code('text', C['SWITCH_CIB']) + r"""
<p>Wynik jest taki sam co do instancji. Różnice to dłuższy start aplikacji (10,4 zamiast 6,5 sekundy) i piętnaście dodatkowych tabel. Przy prawdziwej bazie najdłuższym krokiem będzie kopia zapasowa i ewentualne indeksy ze skryptów CIB seven (moduł 8), a nie start silnika, dlatego warto je zmierzyć na pełnej kopii produkcji.</p>
"""),
("Plan wycofania, sprawdzony", r"""
<p>Plan wycofania, którego nikt nie wypróbował, jest tylko nadzieją. W module 8 sprawdziliśmy, że Camunda 7.24 wstaje na bazie po forku. Tutaj powtarzamy to po prawdziwej pracy forka: Operaton dokończył wysyłki i przyjął nowe zamówienia, a potem wracamy na Camundę:</p>
""" + code('text', C['ROLLBACK']) + r"""
<p>Camunda przejęła bazę razem z zadaniami utworzonymi przez Operaton i dokończyła je bez błędów. Są więc dwie drogi powrotu i warto znać różnicę między nimi:</p>
<table>
<thead><tr><th></th><th>Camunda 7 na bazie po forku</th><th>Odtworzenie kopii sprzed przełączenia</th></tr></thead>
<tbody>
<tr><td>Praca wykonana na forku</td><td>Zostaje</td><td>Ginie: trzeba ją powtórzyć albo pogodzić z systemami zewnętrznymi</td></tr>
<tr><td>Czas w laboratorium</td><td>8,5 s startu</td><td>0,8 s odtworzenia (1,2 MB kopii; w produkcji dużo dłużej)</td></tr>
<tr><td>Ryzyko</td><td>Zmienne zapisane przez fork z klasami <code>org.operaton</code> albo <code>org.cibseven</code> są dla Camundy nieczytelne (moduł 9); w CIB seven zostają dodatkowe tabele</td><td>Wysyłki, płatności i wiadomości wykonane przez fork nie znikają ze świata zewnętrznego</td></tr>
<tr><td>Kiedy wybrać</td><td>Problem z forkiem wychodzi po kilku godzinach albo dniach</td><td>Problem wychodzi od razu, zanim fork wykonał cokolwiek na zewnątrz</td></tr>
</tbody>
</table>
""" + frame('warn', 'Uwaga', 'Ścieżka powrotu ma datę ważności', r"""<p>Powrót na Camundę działa tak długo, jak fork nie zmienia schematu w sposób, którego Camunda nie zna, a kod nie zaczyna zapisywać zmiennych z klasami forka. Po pierwszej aktualizacji forka ze zmianą schematu albo po przejściu na nowe API ścieżka powrotu przestaje istnieć. Warto zapisać, do kiedy jest utrzymywana, i po tym terminie świadomie z niej zrezygnować.</p>""") + r"""
"""),
("Lista kontrolna całej migracji", r"""
<p>Ta lista zbiera najważniejsze sprawdzenia z całego kursu, w kolejności pracy. Każdy punkt odsyła do modułu, w którym jest omówiony i sprawdzony na działającym silniku.</p>
<table>
<thead><tr><th>Moduł</th><th>Sprawdzenie</th></tr></thead>
<tbody>
<tr><td>1–2</td><td>Wybrany fork i powód wyboru zapisane: model wydań, wsparcie, zgodność z obecnym stosem</td></tr>
<tr><td>3</td><td>Inwentaryzacja: zależności, rozszerzenia, wtyczki, klasy w zmiennych, skrypty, klienci REST</td></tr>
<tr><td>4</td><td>Produkcja na Camundzie 7.24; Java i Spring Boot w wersjach wymaganych przez fork</td></tr>
<tr><td>5–6</td><td>Recepta uruchomiona, ręczne poprawki zrobione, pliki <code>META-INF/services</code> sprawdzone z treścią</td></tr>
<tr><td>7</td><td>Modele bez zmian albo świadomie przeniesione do nowej przestrzeni nazw; deskryptory i konfiguracja z nowym prefiksem tam, gdzie fork go wymaga</td></tr>
<tr><td>8</td><td>Skrypty bazy wybrane dla forka i przećwiczone na kopii; kolizja identyfikatorów w dzienniku schematu znana</td></tr>
<tr><td>9</td><td>Zmienne z klasami <code>org.camunda</code> znalezione i przekonwertowane; trwające instancje dokończone na kopii</td></tr>
<tr><td>10</td><td>Workery, klienci REST i aplikacje webowe sprawdzone; uwierzytelnianie REST włączone</td></tr>
<tr><td>11</td><td>Testy dają ten sam wynik co przed migracją; plik konfiguracji testowej i właściwości w kodzie poprawione</td></tr>
<tr><td>12</td><td>Ścieżka poprawek ustalona; Run tylko z <code>--production</code>; monitoring i alerty po nowych nazwach loggerów</td></tr>
<tr><td>13</td><td>Skrypt dnia przełączenia z próby generalnej; plan wycofania z datą ważności</td></tr>
</tbody>
</table>
<p>Jeśli któregoś punktu nie da się odhaczyć, lepiej przesunąć termin przełączenia niż przenieść niewiadomą do produkcji. W całym kursie najwięcej niespodzianek dały rzeczy ciche: plik konfiguracji czytany pod inną nazwą, właściwość ignorowana bez ostrzeżenia, test, który nic nie sprawdzał. Głośne błędy, takie jak nieudana kompilacja, były najłatwiejsze.</p>
"""),
("Kiedy fork przestaje wystarczać", r"""
<p>Fork kupuje czas: pozwala zostać na znanym silniku z poprawkami bezpieczeństwa, bez przepisywania procesów. Nie zmienia natury Camundy 7. To nadal silnik osadzony we wspólnej bazie relacyjnej, z modelem pracy, który znamy od lat. Warto więc od początku zdecydować, czy fork jest celem, czy pomostem.</p>
<table>
<thead><tr><th>Fork jako cel ma sens, gdy</th><th>Pora planować dalej, gdy</th></tr></thead>
<tbody>
<tr><td>Silnik osadzony i transakcje wspólne z aplikacją są ważną częścią projektu</td><td>Skala wymaga rozdzielenia silnika i aplikacji albo wielu klastrów</td></tr>
<tr><td>Procesy są stabilne i nie potrzebują nowych funkcji</td><td>Potrzebne są funkcje, których fork nie rozwija albo rozwija wolniej niż trzeba</td></tr>
<tr><td>Zespół zna Camundę 7 i chce zachować sposób pracy</td><td>Organizacja i tak przechodzi na Camundę 8 albo inny silnik w innych projektach</td></tr>
<tr><td>Sygnały kondycji projektu są dobre (moduł 12)</td><td>Rytm wydań słabnie, poprawki bezpieczeństwa się spóźniają, ubywa osób spoza jednej firmy</td></tr>
</tbody>
</table>
<p>Jeśli fork ma być pomostem, praca z tego kursu nie idzie na marne. Inwentaryzacja, testy porównawcze, wiedza o zmiennych serializowanych Javą i o trwających instancjach przydają się wprost przy przejściu na Camundę 8, którą opisuje osobny kurs na tej stronie. Narzędzia migracji Camundy 8.10 (konwerter diagramów, recepty OpenRewrite do kodu i Data Migrator dla trwających instancji) są projektowane dla Camundy 7. Ich działania na bazie po forku nie sprawdzaliśmy, więc przy takim planie trzeba to zweryfikować na kopii, zanim fork zacznie zapisywać w bazie cokolwiek, czego Camunda 7 nie zna.</p>
""" + frame('c7', 'Operaton i CIB seven', 'Dwa forki, dwa profile ryzyka', r"""<p>Operaton daje poprawki wszystkim co miesiąc, ale tylko w najnowszej linii i bez firmy, która by je gwarantowała. CIB seven ma firmę i długie wsparcie, ale poprawki między wydaniami głównymi są za umową. Oba przeszły w tym kursie te same próby na tej samej aplikacji i bazie. Wybór między nimi to więc w większym stopniu decyzja o modelu utrzymania niż o technice.</p>""") + r"""
"""),
],
quiz=[
("Co powinno być znane przed dniem przełączenia?", ["Nic, wszystko mierzy się w produkcji", "Wszystkie czasy i liczby z próby generalnej na kopii bazy produkcyjnej", "Tylko czas startu forka", "Tylko rozmiar bazy"], 1, "W produkcji nic nie powinno być pierwsze."),
("Jak długo aplikacja była niedostępna przy przełączeniu na Operaton w laboratorium?", ["Kilka minut", "Około 7 sekund", "Godzinę", "Wcale"], 1, "Zatrzymanie, kopia, skrypt i start forka."),
("Co stało się z 666 wysyłkami zaczętymi na Camundzie po przełączeniu?", ["Utworzyły incydenty", "Worker forka dokończył je wszystkie", "Trzeba je było uruchomić od nowa", "Zostały anulowane"], 1, "Zadania zewnętrzne czekały w tej samej tabeli."),
("Czym różnił się przebieg na CIB seven 3.0.0?", ["Instancje nie przeszły", "Dłuższym startem i 15 dodatkowymi tabelami, wynik instancji ten sam", "Wymagał migracji danych", "Nowymi wersjami definicji"], 1, "Łańcuch czterech skryptów trwał 0,19 s."),
("Kiedy wybrać powrót przez odtworzenie kopii sprzed przełączenia?", ["Zawsze", "Gdy problem wyszedł od razu, zanim fork wykonał cokolwiek na zewnątrz", "Po tygodniu pracy forka", "Nigdy"], 1, "Praca wykonana na forku po odtworzeniu ginie."),
("Kiedy ścieżka powrotu na Camundę 7 przestaje działać?", ["Po pierwszym restarcie", "Gdy fork zmieni schemat w nieznany Camundzie sposób albo kod zapisze zmienne z klasami forka", "Po 24 godzinach", "Nigdy nie przestaje"], 1, "Warto zapisać jej datę ważności."),
("Co przenosi się wprost z migracji na fork do późniejszego przejścia na Camundę 8?", ["Kod delegatów bez zmian", "Inwentaryzacja, testy porównawcze i wiedza o zmiennych i trwających instancjach", "Schemat bazy", "Aplikacje webowe"], 1, "Narzędzia C8 na bazie po forku trzeba sprawdzić osobno."),
],
)
