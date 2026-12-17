import html


def code(lang, text):
    return f'<pre><code class="language-{lang}">{html.escape(text.strip())}</code></pre>'


PROPS = """
# build time
# module 3: no Data Index dev service image surprises
quarkus.kogito.devservices.enabled=false
# module 4: no @Retry around generated endpoints
kogito.faultToleranceEnabled=false

# persistence (module 13)
kogito.persistence.type=jdbc
kie.flyway.enabled=true
# module 13: no lost updates with two replicas
kogito.persistence.optimistic.lock=true
quarkus.datasource.db-kind=postgresql
quarkus.datasource.jdbc.url=${DB_URL}
quarkus.datasource.username=${DB_USER}
quarkus.datasource.password=${DB_PASSWORD}

# security (module 19)
quarkus.oidc.auth-server-url=${OIDC_URL}
quarkus.oidc.client-id=orders-service
quarkus.oidc.application-type=service
kogito.security.auth.enabled=true
quarkus.http.auth.permission.all.paths=/*
quarkus.http.auth.permission.all.policy=authenticated
quarkus.http.auth.permission.probes.paths=/q/health/*
quarkus.http.auth.permission.probes.policy=permit

# logs (module 18)
quarkus.log.console.json.enabled=true
"""
