from vis import *


def _c8run(pl):
    return term('terminal · c8run', f"""$ cd c8run
$ ./start.sh  # {'albo' if pl else 'or'}: ./c8run start
… {'uruchamianie Orchestration Cluster i konektorów' if pl else 'starting the Orchestration Cluster and connectors'} …
> {'Operate otwiera się w przeglądarce' if pl else 'Operate opens in the browser'}: http://localhost:8080/operate

$ curl -s localhost:8080/v2/topology
{{ "brokers": [ … ], "clusterSize": 1, "partitionsCount": 1,
  "replicationFactor": 1, "gatewayVersion": "8.10.x" }}

$ ./shutdown.sh  # {'zatrzymanie w porządku' if pl else 'clean shutdown'}""",
        'Start, sprawdzenie i zatrzymanie lokalnego klastra na Linuksie i macOS. Odpowiedź topologii jest skrócona: jeden broker i jedna partycja to typowy układ Camunda 8 Run.' if pl else
        'Starting, checking and stopping the local cluster on Linux and macOS. The topology response is shortened: one broker and one partition is the usual Camunda 8 Run layout.')


def _dock(pl):
    run, wait = ('@run działa', '@off uruchamia się') if pl else ('@run running', '@off starting')
    return dock('Docker Desktop · camunda',
        ['Kontener', 'Obraz', 'Porty', 'Stan'] if pl else ['Container', 'Image', 'Ports', 'Status'],
        [['orchestration', '`camunda/camunda:8.10`', '8080, 26500', run],
         ['connectors', '`camunda/connectors-bundle`', '8085', run],
         ['elasticsearch', '`elasticsearch`', '9200', run],
         ['optimize', '`camunda/optimize`', '8083', run],
         ['keycloak', '`keycloak`', '18080', wait]],
        ('Pełniejszy zestaw z pliku Compose, tak jak widać go w Docker Desktop albo po <code>docker compose ps</code>. Widok jest uproszczony, a dokładne nazwy, porty i skład usług zależą od pliku dla danej wersji. Rdzeń to jeden kontener z obrazem <code>camunda/camunda</code>.') if pl else
        ('A fuller set from a Compose file, as Docker Desktop or <code>docker compose ps</code> shows it. The view is simplified, and the exact names, ports and services depend on the file for the given version. The core is one container with the <code>camunda/camunda</code> image.'))


def _modeler(pl):
    d = bpmn([('start', 'Zamówienie przyjęte' if pl else 'Order received'),
              ('task:service', 'Zarezerwuj towar' if pl else 'Reserve stock', {'hl': True}),
              ('end', 'Koniec' if pl else 'Done')], chrome=True, w=470, h=140)
    side = (f'<div class="app-side" style="border-left:1px solid var(--line);border-right:0"><b>{"Właściwości" if pl else "Properties"}</b>'
            '<div><span class="mark">1</span>Task definition</div>' + kv([('Type', 'reserve-stock'), ('Retries', '3')], '4px 8px') +
            '<div><span class="mark">2</span>General</div>' + kv([('ID', 'ReserveStock')], '4px 8px') + '</div>')
    cap = ('<span class="mark">1</span>Typ zadania łączy model z workerem, a liczba ponowień mówi, ile razy silnik ponowi job po błędzie technicznym. <span class="mark">2</span>Id elementu przyda się w testach i w Operate.' if pl else
           '<span class="mark">1</span>The job type links the model with a worker, and the retries say how many times the engine retries the job after a technical failure. <span class="mark">2</span>The element id is what tests and Operate refer to.')
    return win('order.bpmn · Desktop Modeler', f'<div class="app" style="grid-template-columns:1fr 250px"><div class="app-main diag">{d}</div>{side}</div>', cap)


def _operate(pl):
    d = bpmn([('start', ''), ('task:service', 'Zarezerwuj towar' if pl else 'Reserve stock'), ('end', '')], token=1, done=1, chrome=True, w=470, h=140)
    d = d.replace('</svg>', f'<text class="mu" x="235" y="130" text-anchor="middle">{"job reserve-stock czeka na workera" if pl else "job reserve-stock waits for a worker"}</text></svg>')
    rows = (['order · A-1001 · aktywna', 'order · A-1002 · aktywna', 'order · A-0999 · anulowana'] if pl else
            ['order · A-1001 · active', 'order · A-1002 · active', 'order · A-0999 · canceled'])
    main = d + kv([('Zmienne' if pl else 'Variables', 'orderId = "A-1001"'), ('Incydenty' if pl else 'Incidents', 'brak' if pl else 'none')], '6px 0 0')
    return app('localhost:8080/operate', 'Instancje' if pl else 'Instances', rows, main,
        'Schematyczny widok Operate: lista instancji po lewej, a po prawej diagram z liczbą tokenów na zadaniu. Przebyta ścieżka jest zaznaczona na zielono.' if pl else
        'A schematic Operate view: the instance list on the left, and on the right the diagram with the number of tokens on the task. The path already taken is marked in green.')


def _docker_cmds(pl):
    return term('terminal · docker', f"""$ docker compose -f docker-compose-full.yaml up -d
$ docker compose ps  # {'stan usług' if pl else 'service status'}
$ docker compose logs -f orchestration  # {'logi rdzenia' if pl else 'core logs'}
$ docker stats --no-stream  # {'zużycie pamięci przez kontenery' if pl else 'memory used by the containers'}
$ docker compose down  # {'zatrzymanie, dane w wolumenach zostają' if pl else 'stop; data in volumes is kept'}""")


def _paths(pl):
    t = (lambda a, b: a if pl else b)
    boxes = [
        (10, 20, 170, 56, 'Desktop Modeler', t('pliki .bpmn .dmn .form', '.bpmn .dmn .form files')),
        (255, 20, 200, 56, t('Repozytorium git', 'Git repository'), t('model + worker w jednym PR', 'model + worker in one PR')),
        (10, 134, 170, 56, 'Camunda Hub', t('przeglądarka, zespół', 'browser, team')),
        (530, 77, 180, 56, t('Klaster', 'Cluster'), 'localhost:8080', 'acc'),
    ]
    lines = [
        ('M180 48H253', 'commit', 217, 40),
        ('M455 48H490V92H528', 'CI/CD', 490, 40),
        ('M95 76V100H490', t('Deploy prosto z modelera (lokalnie)', 'Deploy straight from the modeler (locally)'), 300, 94, 'dash'),
        ('M180 162H490V118H528', t('Deploy z Hub', 'Deploy from Hub'), 330, 156),
    ]
    return flow(720, 210, boxes, lines,
        t('Lokalnie wygodnie jest wdrażać prosto z modelera. W projekcie model powinien trafiać do klastra tą samą drogą co kod: przez repozytorium i pipeline.',
          'Locally it is convenient to deploy straight from the modeler. In a project the model should reach the cluster the same way as the code: through the repository and the pipeline.'))


def _curl(pl):
    return term('terminal · REST API v2', """$ curl -s -X POST localhost:8080/v2/deployments -F resources=@order.bpmn
{ "deployments": [ { "processDefinition": { "processDefinitionId": "order",
    "processDefinitionVersion": 1, "processDefinitionKey": "2251799813685249" } } ] }

$ curl -s -X POST localhost:8080/v2/process-instances -H 'Content-Type: application/json' \\
    -d '{"processDefinitionId":"order","variables":{"orderId":"A-1001"}}'
{ "processDefinitionId": "order", "processInstanceKey": "2251799813685251", … }""",
        'To samo z terminala, z odpowiedziami klastra (skróconymi; klucze będą u Ciebie inne). Zwróć uwagę na parę <code>processDefinitionId</code> i <code>processDefinitionKey</code>.' if pl else
        'The same from a terminal, with the cluster\'s responses (shortened; your keys will differ). Note the pair <code>processDefinitionId</code> and <code>processDefinitionKey</code>.')


VIS = [
    (1, 3, _c8run(True), _c8run(False)),
    (2, 3, _dock(True), _dock(False)),
    (2, 3, _docker_cmds(True), _docker_cmds(False)),
    (3, 2, _paths(True), _paths(False)),
    (5, 3, _curl(True), _curl(False)),
    (4, 2, _modeler(True), _modeler(False)),
    (5, 4, _operate(True), _operate(False)),
]
