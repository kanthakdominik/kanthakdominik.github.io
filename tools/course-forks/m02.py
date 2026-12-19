import os, runpy
here = os.path.dirname(os.path.abspath(__file__))
H = runpy.run_path(os.path.join(here, 'common.py'))
C = runpy.run_path(os.path.join(here, 'm02_code.py'))
code, frame = H['code'], H['frame']

M = dict(
n=2, t="Operaton i CIB seven z bliska", short="Operaton i CIB seven", track="Decyzja",
intro="Oba forki wyrosły z tego samego kodu i w październiku 2024 roku powstały w odstępie tygodnia, ale dziś są różnymi projektami: innymi ludźmi, innym rytmem wydań i innym podejściem do zmian. Ten moduł pokazuje je z bliska na liczbach z repozytoriów i z dokumentacji: kto je tworzy, jakie linie wersji są utrzymywane, co dodały ponad Camundę 7.24 i jak wybrać między nimi. Jedna lekcja krótko opisuje trzy pozostałe forki.",
lessons=[
("Kto tworzy każdy z forków", r"""
<p>Kod obu forków jest otwarty, więc o ludziach za projektem najwięcej mówi historia commitów. Pobraliśmy oba repozytoria (bez treści plików, sama historia wystarczy) i policzyliśmy aktywność z ostatnich sześciu miesięcy, od czerwca do grudnia 2026 roku:</p>
""" + code('text', C['GIT']) + r"""
<p>Liczba osób jest taka sama, 18 w każdym projekcie, ale struktura jest zupełnie inna. W Operatonie jedna osoba zrobiła ponad połowę commitów ludzi, a reszta rozkłada się na wielu uczestników z różnych firm, co widać po domenach adresów: firmy konsultingowe, małe software house'y, a nawet duży przewoźnik kolejowy. Do tego prawie tyle samo commitów robią boty aktualizujące zależności. W CIB seven trzy najbardziej aktywne osoby pracują w podobnym tempie, ale trzy czwarte commitów pochodzi z adresów jednej firmy, CIB software z Monachium.</p>
<table>
<thead><tr><th>Cecha</th><th>Operaton</th><th>CIB seven</th></tr></thead>
<tbody>
<tr><td>Kto prowadzi projekt</td><td>Społeczność bez jednej firmy w centrum, decyzje publicznie na GitHubie</td><td>CIB software GmbH, która sprzedaje też wsparcie</td></tr>
<tr><td>Ludzie w ostatnich 6 miesiącach</td><td>18 osób, 505 commitów</td><td>18 osób, 262 commity</td></tr>
<tr><td>Koncentracja</td><td>Jedna osoba ma 54% commitów ludzi</td><td>Jedna firma ma 77% commitów</td></tr>
<tr><td>Automatyzacja</td><td>477 commitów botów aktualizujących zależności</td><td>Brak commitów botów w głównej gałęzi</td></tr>
<tr><td>Licencja</td><td>Apache 2.0</td><td>Apache 2.0</td></tr>
</tbody>
</table>
<p>Żaden z tych układów nie jest lepszy sam w sobie. W Operatonie ryzykiem jest zależność od jednej bardzo aktywnej osoby, a zaletą jest to, że żadna firma nie może zmienić kierunku projektu sama. W CIB seven ryzykiem jest zależność od decyzji biznesowych jednej firmy, a zaletą jest to, że ta firma ma pieniądze z wsparcia i powód, żeby projekt utrzymywać.</p>
""" + frame('tip', 'Wskazówka', 'Zrób to samo przed decyzją', r"""<p>Liczby w tej lekcji są z grudnia 2026 roku. Zanim wybierzesz fork, powtórz te komendy na aktualnym repozytorium. Pobranie samej historii z <code>--filter=blob:none</code> trwa kilkanaście sekund, a daje obraz, którego nie znajdziesz na stronie projektu.</p>""") + r"""
"""),
("Linie wersji i ich wsparcie", r"""
<p>Najważniejsza praktyczna różnica między forkami to to, które wersje są utrzymywane i na jakim stosie działają. Od tego zależy, czy twoja aplikacja na Spring Boot 3.5 może przejść na fork bez jednoczesnej migracji Spring Boota. Historia tagów pokazuje rytm wydań:</p>
""" + code('text', C['TAGS']) + r"""
<p>Operaton wydaje nową wersję poprawkową mniej więcej co miesiąc, zawsze w piątek. CIB seven publikuje wersje minor dwa razy w roku, w maju i w listopadzie, a poprawki w obrębie linii między nimi. Polityka wsparcia jest opisana w obu projektach, ale w różnych miejscach: Operaton ma ją w pliku <code>SECURITY.md</code>, CIB seven na stronie harmonogramu wydań w dokumentacji.</p>
""" + code('text', C['SECURITY']) + r"""
<table>
<thead><tr><th>Linia</th><th>Spring Boot</th><th>Pierwsze wydanie</th><th>Status w grudniu 2026</th></tr></thead>
<tbody>
<tr><td>Operaton 1.1.x</td><td>3.5</td><td>luty 2026</td><td>Koniec wsparcia, ostatnia 1.1.5 z lipca 2026</td></tr>
<tr><td>Operaton 2.1.x</td><td>4.0</td><td>kwiecień 2026</td><td>Koniec wsparcia, ostatnia 2.1.6</td></tr>
<tr><td>Operaton 2.2.x</td><td>4.1</td><td>październik 2026</td><td>Jedyna utrzymywana linia</td></tr>
<tr><td>CIB seven 2.1.x</td><td>3.5</td><td>listopad 2025</td><td>Utrzymanie do maja 2027, oparta na Camundzie 7.24</td></tr>
<tr><td>CIB seven 2.2.x</td><td>3.5 albo 4.0</td><td>maj 2026</td><td>Utrzymanie do listopada 2027</td></tr>
<tr><td>CIB seven 3.0.x</td><td>4.1</td><td>listopad 2026</td><td>Najnowsza, planowo do maja 2028</td></tr>
</tbody>
</table>
<ol>
<li><strong>Operaton wymaga dziś Spring Boota 4.</strong> Linia 1.1.x na Spring Boot 3.5 była dokładną kontynuacją Camundy 7.24 i świetnym pierwszym krokiem, ale od lata 2026 nie dostaje poprawek. Kto wybiera Operaton, musi zaplanować Spring Boot 4 razem z migracją.</li>
<li><strong>CIB seven daje więcej czasu na Spring Boot 3.5.</strong> Linia 2.2 buduje się w dwóch wariantach, dla Spring Boota 3.5 i 4.0, i ma wsparcie do listopada 2027 roku. To jedyna dziś utrzymywana droga z Camundy 7 na fork bez zmiany Spring Boota.</li>
<li><strong>Obie najnowsze linie idą dalej.</strong> Operaton 2.2 i CIB seven 3.0 działają na Spring Boot 4.1 i Jakarta EE 11. CIB seven 3.0 dodatkowo przeszedł na Jackson 3 i usunął stare aplikacje Cockpit, Tasklist i Admin. Moduł 4 pokazuje, co to oznacza dla kodu.</li>
</ol>
"""),
("Co forki dodały ponad Camundę 7.24", r"""
<p>Oba projekty zaczęły od parytetu z Camundą 7.24, ale po roku każdy ma własne nowości. Część z nich to zwykła modernizacja stosu, część to nowe funkcje, a część to zmiany, które wpływają na migrację, bo zmieniają zachowanie domyślne. Poniżej zestawienie na podstawie notatek do wydań obu projektów:</p>
<table>
<thead><tr><th>Obszar</th><th>Operaton 2.2</th><th>CIB seven 3.0</th></tr></thead>
<tbody>
<tr><td>Stos</td><td>Spring Boot 4.1, Jakarta EE 11, Java 17/21/25, JUnit 6</td><td>Spring Boot 4.1, Jakarta EE 11, Java 17–25, Jackson 3</td></tr>
<tr><td>Aplikacje webowe</td><td>Stare Cockpit, Tasklist, Admin plus nowe <em>webapps-neo</em> jako podgląd techniczny</td><td>Tylko nowy webclient, stare aplikacje usunięte</td></tr>
<tr><td>Modelowanie</td><td>Własna przestrzeń nazw <code>operaton:</code> obok <code>camunda:</code></td><td>Wbudowany modeler w przeglądarce z własnymi tabelami</td></tr>
<tr><td>Job executor</td><td>Pobieranie zadań z <code>SKIP LOCKED</code></td><td>Ponawianie zadań zewnętrznych według cyklu</td></tr>
<tr><td>AI</td><td>Brak w rdzeniu</td><td>AI Agent Connector, wtyczka MCP dla REST API</td></tr>
<tr><td>Bezpieczeństwo</td><td>Przypięte wersje Netty i Jackson z poprawkami</td><td>Lista zabronionych wyrażeń i skryptów włączona domyślnie</td></tr>
<tr><td>Schemat bazy</td><td>Wersja 7.25, te same tabele co 7.24</td><td>Wersja 3.0 z nowym indeksem i opcjonalnymi tabelami webclienta</td></tr>
</tbody>
</table>
<p>Najważniejsza obserwacja jest taka, że CIB seven zmienia więcej. Ma własny interfejs, modeler i funkcje AI, a w wersji 3.0 usunął stare aplikacje webowe i zaostrzył bezpieczeństwo wyrażeń. Operaton trzyma się bliżej Camundy 7: stare aplikacje nadal działają, a nowe są dodatkiem, który trzeba włączyć. To nie jest ocena, tylko różnica w strategii, ale ma bezpośredni wpływ na migrację.</p>
""" + frame('c7', 'CIB seven', 'Nowe tabele pojawiają się same', r"""<p>W laboratorium uruchomiliśmy CIB seven 2.2.0 na kopii bazy z Camundy 7.24 z domyślnym ustawieniem <code>schema-update: true</code>. Silnik bez pytania utworzył dziewięć nowych tabel modelera i czatu (<code>mod_*</code>, <code>chat_messages</code>), a liczba tabel w bazie wzrosła z 49 do 58. W wersji 3.0 te tabele są już opcjonalne i kontroluje je ustawienie <code>webclientExtensionsEnabled</code>. Moduł 8 wraca do tego szczegółowo.</p>""") + r"""
""" + frame('c7', 'Operaton', 'Nowe aplikacje są wyłączone domyślnie', r"""<p>W Operatonie 2.2 nowe aplikacje webowe trzeba włączyć właściwością <code>operaton.bpm.webapp.neo.enabled=true</code>. Wtedy działają pod adresem głównym aplikacji, a stare zostają pod <code>/operaton/</code>. Bez tej właściwości wszystko wygląda tak jak w Camundzie 7, tylko z inną ścieżką.</p>""") + r"""
"""),
("Trzy pozostałe forki w skrócie", r"""
<p>Operaton i CIB seven są największe i najstarsze, dlatego kurs skupia się na nich. Pod koniec 2026 roku regularnie wydaje nowe wersje jeszcze trzech forków. Mechanizm migracji jest w nich podobny (zmiana pakietów i zależności, ta sama baza), więc to, czego nauczysz się tutaj, w dużej części przenosi się także na nie.</p>
<table>
<thead><tr><th>Fork</th><th>Kto za nim stoi</th><th>Najnowsze wydanie</th><th>Wyróżnik</th></tr></thead>
<tbody>
<tr><td>Fluxnova</td><td>FINOS, fundacja fintech w Linux Foundation; wśród wspierających Fidelity, NatWest, Deutsche Bank, Capital One, BMO</td><td>3.1.1, październik 2026, Spring Boot 4.0</td><td>Neutralne zarządzanie fundacji, stopniowe zastępowanie części Camundy własnymi, na przykład Cockpitu</td></tr>
<tr><td>EximeeBPMS</td><td>Consdata S.A. z Poznania</td><td>1.4.1, listopad 2026, Spring Boot 4.1</td><td>Fork z 7.23.0 z marca 2025; bezpieczeństwo skryptów, zdarzenia biznesowe przez transakcyjny outbox, usunięty CMMN</td></tr>
<tr><td>OrqueIO</td><td>Zespół z Paryża, założyciele z doświadczeniem w Carrefour</td><td>2.2.0, grudzień 2026, Spring Boot 4.1</td><td>Jedna otwarta edycja, obietnica wsparcia do 2032 roku, mała społeczność</td></tr>
</tbody>
</table>
<ol>
<li><strong>Fluxnova</strong> pasuje do organizacji z branży finansowej, które cenią zarządzanie przez fundację bardziej niż zgodność z Camundą 7, bo projekt świadomie od niej odchodzi.</li>
<li><strong>EximeeBPMS</strong> jest ciekawy dla zespołów w Polsce, bo wsparcie i umowę można podpisać z lokalną firmą. Zaczął od 7.23, a potem dociągnął zmiany z 7.24.</li>
<li><strong>OrqueIO</strong> ma najnowszy stos i długą obietnicę wsparcia, ale najmniejszą społeczność, więc pytanie o długoterminową kondycję jest tu najważniejsze.</li>
</ol>
<p>Szczegółowe porównanie wszystkich pięciu forków, z historią ich powstania, jest na stronie <a href="/pl/knowledge/engines/camunda-7-forks/">Forki Camundy 7</a> w bazie wiedzy.</p>
"""),
("Jak wybrać między Operatonem a CIB seven", r"""
<p>Wybór forka to decyzja o dostawcy na lata, więc warto ją podjąć według jawnych kryteriów, a nie według tego, który projekt ma ładniejszą stronę. Poniższa tabela łączy fakty z poprzednich lekcji w pytania, na które twój zespół powinien odpowiedzieć:</p>
<table>
<thead><tr><th>Pytanie</th><th>Wskazuje na Operaton</th><th>Wskazuje na CIB seven</th></tr></thead>
<tbody>
<tr><td>Czy możesz teraz przejść na Spring Boot 4?</td><td>Tak, to i tak w planie</td><td>Nie, potrzebujesz jeszcze roku na Spring Boot 3.5 (linia 2.2)</td></tr>
<tr><td>Czy potrzebujesz umowy wsparcia?</td><td>Wystarczy firma partnerska albo własny zespół</td><td>Tak, najlepiej od firmy, która rozwija silnik</td></tr>
<tr><td>Jak bardzo zależy ci na bliskości do Camundy 7?</td><td>Bardzo, chcesz zostawić drogę do Camundy 8 otwartą</td><td>Mniej, nowe funkcje są ważniejsze</td></tr>
<tr><td>Czy operatorzy używają Cockpitu codziennie?</td><td>Tak, Cockpit zostaje w znanej formie</td><td>Akceptujesz nowy interfejs webclienta</td></tr>
<tr><td>Czy chcesz funkcji AI i modelera w przeglądarce?</td><td>Nie są potrzebne</td><td>Tak</td></tr>
<tr><td>Jak często chcesz aktualizować?</td><td>Co miesiąc, małymi krokami</td><td>Dwa razy w roku, większymi krokami</td></tr>
</tbody>
</table>
<p>Jeśli odpowiedzi rozkładają się po równo, rozstrzygają zwykle dwie pierwsze. Kurs przeprowadza aplikację na oba forki, więc możesz zrobić to, co my w laboratorium: przenieść kopię swojej aplikacji na oba i porównać, ile ręcznych poprawek wymaga każdy z nich. W naszej aplikacji zamówień wyniki tego porównania zbiera moduł 13.</p>
""" + frame('prod', 'Z życia projektu', 'Decyzję zapisz', r"""<p>Zapisz wybór w krótkim dokumencie decyzji architektonicznej: wybrany fork, linia wersji, powód, data przeglądu i warunki, przy których decyzję zmienisz (na przykład spadek aktywności projektu poniżej określonego poziomu). Za rok ktoś zapyta, dlaczego akurat ten fork, a liczby z tej lekcji będą już nieaktualne.</p>""") + r"""
"""),
],
quiz=[
("Ile osób commitowało do każdego z forków w drugiej połowie 2026 roku?", ["Po 5", "Po 18", "Operaton 100, CIB seven 10", "Po 50"], 1, "Po 18 osób, ale z inną strukturą aktywności."),
("Co jest głównym ryzykiem struktury projektu CIB seven?", ["Brak licencji", "Zależność od decyzji jednej firmy", "Brak wydań", "Brak Javy 17"], 1, "Trzy czwarte commitów pochodzi z adresów CIB software."),
("Która linia Operatona była utrzymywana w grudniu 2026?", ["1.1.x", "2.1.x", "2.2.x", "Wszystkie"], 2, "SECURITY.md: tylko 2.2.x; 1.1.5 była ostatnią wersją na Spring Boot 3.5."),
("Która dziś utrzymywana linia forka pozwala zostać na Spring Boot 3.5?", ["Operaton 2.2", "CIB seven 2.2", "CIB seven 3.0", "Żadna"], 1, "CIB seven 2.2 buduje warianty dla Spring Boota 3.5 i 4.0, wsparcie do listopada 2027."),
("Co CIB seven 3.0 zrobił ze starymi aplikacjami Cockpit, Tasklist i Admin?", ["Nic", "Usunął je, został webclient", "Przeniósł pod /operaton", "Uczynił płatnymi"], 1, "W 3.0 jest tylko nowy webclient."),
("Co stało się po starcie CIB seven 2.2.0 na kopii bazy Camundy 7.24 z schema-update: true?", ["Nic", "Silnik utworzył 9 nowych tabel modelera i czatu", "Usunął historię", "Zmienił nazwy tabel ACT_"], 1, "Liczba tabel wzrosła z 49 do 58."),
("Jak włącza się nowe aplikacje webowe w Operatonie 2.2?", ["Są zawsze włączone", "Właściwością operaton.bpm.webapp.neo.enabled=true", "Osobną licencją", "Nie da się"], 1, "Domyślnie są wyłączone."),
],
)
