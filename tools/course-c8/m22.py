M = dict(
n=22, t="Wdrożenie: SaaS i Self-Managed z Helmem", short="Wdrożenie", track="Operacje i jakość",
intro="Jak Camunda 8 trafia na środowiska: SaaS i Hub, Self-Managed na Kubernetesie z Helm chartem 15.x, tryby topologii, zewnętrzne bazy po usunięciu podchartów Bitnami, licencja i lista kontrolna przed pierwszym produkcyjnym wdrożeniem.",
lessons=[
("SaaS czy Self-Managed", r"""
<p>Pierwsza decyzja wdrożeniowa dotyczy tego, kto utrzymuje platformę. W SaaS Camunda prowadzi klaster za ciebie: aktualizacje, kopie zapasowe, skalowanie i dostępność są po stronie dostawcy, a ty zarządzasz projektami, środowiskami i dostępem. W Self-Managed uruchamiasz wszystko sam, zwykle na Kubernetesie, i odpowiadasz za każdy z tych obszarów.</p>
<table>
<thead><tr><th>Kryterium</th><th>SaaS</th><th>Self-Managed</th></tr></thead>
<tbody>
<tr><td>Kto robi upgrade'y i backup</td><td>Camunda</td><td>twój zespół</td></tr>
<tr><td>Gdzie są dane</td><td>w regionie wybranym przy zakładaniu klastra</td><td>tam, gdzie postawisz infrastrukturę</td></tr>
<tr><td>Dostęp do systemów wewnętrznych</td><td>przez sieć publiczną albo prywatne połączenia, workery i tak działają u ciebie</td><td>bezpośrednio, w twojej sieci</td></tr>
<tr><td>Potrzebne kompetencje</td><td>modelowanie, programowanie, operacje biznesowe</td><td>dodatkowo Kubernetes, Elasticsearch lub baza, monitoring</td></tr>
</tbody>
</table>
<p>W obu modelach workery są twoimi aplikacjami i działają w twojej infrastrukturze. To ważne przy rozmowach z działem bezpieczeństwa: silnik w SaaS nie łączy się z twoimi systemami, to workery łączą się z silnikiem i same wołają systemy wewnętrzne.</p>
<aside class="call tip"><div class="call-h"><span class="tag">Wskazówka</span><b>Domyślnie SaaS, chyba że jest powód</b></div><p>Jeśli nie ma twardych wymagań co do lokalizacji danych albo pracy bez dostępu do internetu, SaaS zwykle wychodzi taniej, licząc czas zespołu. Self-Managed wybiera się świadomie, z ludźmi, którzy będą go utrzymywać.</p></aside>
"""),
("Hub: workspace, projekt, środowisko", r"""
<p>W 8.10 konsola SaaS zmieniła się w Hub i zmieniły się nazwy. Workspace (wcześniej Project) grupuje pracę zespołu. Project (wcześniej Process application) to zestaw modeli, formularzy i decyzji, które wdraża się razem. Environment (wcześniej Cluster) to środowisko, na które się wdraża, na przykład dev, test i prod. Hub ma też katalog zasobów do ponownego użycia, menedżer poświadczeń i API w wersji 2.</p>
<p>Starsze artykuły i odpowiedzi na forach używają starych nazw. Przy czytaniu materiałów sprzed 8.10 warto mieć w głowie tę tabelkę tłumaczeń, bo „utwórz nowy projekt” znaczy dziś co innego niż rok temu.</p>
<table>
<thead><tr><th>Do 8.9</th><th>Od 8.10</th></tr></thead>
<tbody>
<tr><td>Project</td><td>Workspace</td></tr>
<tr><td>Process application</td><td>Project</td></tr>
<tr><td>Cluster</td><td>Environment</td></tr>
</tbody>
</table>
"""),
("Helm chart i tryby topologii", r"""
<p>Self-Managed na Kubernetesie instaluje się oficjalnym Helm chartem Camundy. Dla 8.10 jest to chart w wersji 15.x. Zalecany jest Helm 4, a Helm 3 (od 3.10) jest wspierany do 10 lutego 2027, więc nowe instalacje warto od razu robić na Helmie 4.</p>
<p>Nowością 8.10 jest ustawienie <code>global.topology.mode</code>, które mówi, co ten konkretny release ma zainstalować:</p>
<table>
<thead><tr><th>Tryb</th><th>Co instaluje</th><th>Kiedy</th></tr></thead>
<tbody>
<tr><td><code>combined</code></td><td>wszystko w jednym release</td><td>prostsze środowiska, dev, test</td></tr>
<tr><td><code>orchestration</code></td><td>klaster orkiestracji</td><td>produkcja z rozdzielonymi warstwami</td></tr>
<tr><td><code>hub</code></td><td>komponenty zarządcze (Hub, Web Modeler)</td><td>jeden Hub dla wielu klastrów</td></tr>
<tr><td><code>optimize</code></td><td>Optimize</td><td>gdy analityka ma osobny cykl życia</td></tr>
</tbody>
</table>
<p>Rozdzielenie pozwala na przykład mieć jeden Hub dla kilku klastrów orkiestracji albo aktualizować Optimize niezależnie. Klaster orkiestracji to w 8.10 jeden obraz <code>camunda/camunda</code>: osobne obrazy Zeebe, Operate i Tasklist usunięto. Do migracji plików values ze starszych wersji Camunda udostępnia Helm Toolkit.</p>
<pre><code class="language-bash">helm repo add camunda https://helm.camunda.io
helm repo update
helm install camunda camunda/camunda-platform \
  --version 15.x.x \
  --namespace camunda --create-namespace \
  -f values-prod.yaml
</code></pre>
<p>Numer wersji charta przypinaj dokładnie w konfiguracji wdrożenia. „Najnowsza” wersja w pipeline to przepis na niezamierzony upgrade w piątek po południu.</p>
"""),
("Zależności: baza, wyszukiwarka, Keycloak", r"""
<p>Do 8.9 chart mógł postawić PostgreSQL, Elasticsearch i Keycloak jako podcharty Bitnami. W 8.10 te podcharty usunięto. To nie przeszkoda, tylko sygnał: zależności, na których leżą dane produkcyjne, powinny być utrzymywane jak każda inna baza w firmie, a nie jako efekt uboczny instalacji Camundy.</p>
<ul>
<li><strong>Magazyn drugorzędny</strong> (dane do wyszukiwania dla Operate, Tasklist i API): Elasticsearch 8.19+ lub 9.4+, OpenSearch 2.19+ lub 3.6+, albo od 8.9 relacyjna baza danych. Najprościej użyć usługi zarządzanej dostawcy chmury.</li>
<li><strong>PostgreSQL</strong> dla Web Modelera i Management Identity: najlepiej usługa zarządzana z kopiami zapasowymi.</li>
<li><strong>Dostawca tożsamości</strong>: Keycloak 26.x utrzymywany osobno albo firmowy dostawca OIDC.</li>
</ul>
<p>Dla środowisk deweloperskich zostają gotowe pliki Docker Compose i Camunda 8 Run, które same stawiają potrzebne zależności. Na produkcji takiego skrótu nie ma i dobrze.</p>
<aside class="call c7"><div class="call-h"><span class="tag">W Camunda 7</span><b>Jedna baza wystarczała</b></div><p>Wdrożenie C7 to była aplikacja Spring Boot z silnikiem i relacyjna baza. W C8 dochodzi klaster brokerów z własnym dyskiem, magazyn drugorzędny i dostawca tożsamości. Więcej elementów to więcej pracy operacyjnej, ale też niezależne skalowanie każdego z nich.</p></aside>
"""),
("Licencja i lista kontrolna przed produkcją", r"""
<p>Self-Managed można uruchomić bez licencji do celów deweloperskich i testowych, ale użycie produkcyjne wymaga licencji Enterprise, a klucz licencji podaje się w konfiguracji. Komponenty bez klucza pokazują informację o braku licencji. Warunki licencji czytaj u źródła, bo zmieniały się kilka razy.</p>
<p>Przed pierwszym wdrożeniem produkcyjnym przejdź przez listę kontrolną:</p>
<ol>
<li>Liczba brokerów, partycji i współczynnik replikacji są dobrane do obciążenia i opisane, bo liczby partycji nie zmienia się łatwo.</li>
<li>Dyski brokerów są szybkie i trwałe, a ich zapełnienie jest monitorowane.</li>
<li>Kopie zapasowe są skonfigurowane i co najmniej raz odtworzone na innym środowisku.</li>
<li>Logowanie jest przez OIDC, autoryzacje są włączone, a klienci mają minimalne uprawnienia.</li>
<li>Sekrety pochodzą z menedżera sekretów, nie z plików values w repozytorium.</li>
<li>Metryki i alerty działają, zanim przyjdzie pierwszy ruch.</li>
<li>Jest opisana ścieżka upgrade'u i ktoś jest za nią odpowiedzialny.</li>
</ol>
<aside class="call prod"><div class="call-h"><span class="tag">Z życia projektu</span><b>Backup, którego nikt nie odtworzył</b></div><p>Zespół miał skonfigurowane kopie zapasowe od pierwszego dnia. Przy pierwszej awarii okazało się, że kopie Zeebe i Elasticsearch były robione w różnych momentach i po odtworzeniu Operate pokazywał instancje, których silnik już nie znał. Próbne odtworzenie przed startem wykryłoby to w godzinę.</p></aside>
"""),
],
quiz=[
("Kto uruchamia workery w modelu SaaS?", ["Camunda", "Ty, w swojej infrastrukturze", "Nikt, są wbudowane", "Dostawca chmury"], 1, "Workery są zawsze twoimi aplikacjami."),
("Jak w 8.10 nazywa się to, co wcześniej było klastrem w konsoli?", ["Workspace", "Project", "Environment", "Catalog"], 2, "Cluster zmienił nazwę na Environment."),
("Co określa global.topology.mode w Helm charcie 8.10?", ["Liczbę partycji", "Które części platformy instaluje dany release", "Wersję Javy", "Tryb logowania"], 1, "Tryby combined, orchestration, hub i optimize."),
("Do kiedy Helm 3 jest wspierany z chartem dla 8.10?", ["Bez ograniczeń", "Do 10 lutego 2027", "Do końca 2026", "Nie jest wspierany"], 1, "Helm 4 jest zalecany, Helm 3 do 10.02.2027."),
("Co zmieniło się w 8.10 w podchartach zależności?", ["Dodano Kafkę", "Usunięto podcharty Bitnami (PostgreSQL, Elasticsearch, Keycloak)", "Dodano MongoDB", "Nic"], 1, "Zależności utrzymuje się teraz osobno."),
("Jaki obraz uruchamia klaster orkiestracji w 8.10?", ["camunda/zeebe", "camunda/operate", "camunda/camunda", "camunda/tasklist"], 2, "Osobne obrazy usunięto, został jeden."),
("Czego wymaga produkcyjne użycie Self-Managed?", ["Niczego", "Licencji Enterprise", "Konta SaaS", "Kubernetes 2.0"], 1, "Produkcja wymaga klucza licencji."),
],
)

import os as _os, runpy as _runpy
_X = _runpy.run_path(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'm22_more.py'))
M['lessons'] = [(t, h + _X['PL'][i]) for i, (t, h) in enumerate(M['lessons'])]
