# SDIA Orders — Examen Systèmes Distribués

**Mustapha Aarab** · Master **SDIA**, ENSET Mohammedia / Casablanca, UH2C<br/>
Pr **Mohamed YOUSSFI** · 30 novembre 2026

Micro-services Java 17 / Spring Boot 3, CQRS et Event Sourcing avec Axon, MySQL, Kafka Streams, Keycloak et React.

La construction et les reprises sont suivies dans [HANDOFF.md](HANDOFF.md).

Le rapport complet en français est disponible en [PDF](docs/rapport-complet.pdf), en [Word modifiable](docs/rapport-complet.docx) et en [Markdown](docs/rapport.md). Il comprend 16 captures réelles, 5 schémas, les 11 parties du sujet et les preuves de validation.

## Démarrage rapide — 10 lignes

Prévoir environ 8 Go de mémoire pour Docker Desktop et 20 Go de disque libre pour les images, dépendances et caches de build. Le premier build télécharge les dépendances.

```sh
git clone https://github.com/mustapha005/-Examen-blan.git
cd ./-Examen-blan
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 900
docker compose ps
# Interface : http://localhost:5173
# Admin : admin / admin ; client : client / client
# API : http://localhost:8888 ; Keycloak : http://localhost:8080
python scripts/smoke.py --stage all
docker compose logs --tail 50 order-service analytics-service
```

Les volumes conservent les données. Arrêt : `docker compose down`. Le test crée ses propres données de démonstration et n'efface rien.

## Utilisation

1. Se connecter dans [l'interface](http://localhost:5173) par Keycloak.
2. Avec **admin**, ajouter un client, une catégorie et des produits. Les écritures répondent **202 Accepted** et les vues apparaissent ensuite.
3. Créer une commande : prix issus du catalogue, remise en pourcentage dans l'interface et en taux dans l'API.
4. Activer : la saga réserve les produits. Un refus restitue les réservations acceptées et conserve la commande CREATED.
5. Préparer, expédier, livrer. L'abandon avant préparation restitue le stock réservé.
6. Avec **client**, créer son profil puis ses commandes. Les données d'autres clients sont refusées.
7. Le tableau ADMIN reçoit les fenêtres Kafka par SSE. Il compte les **créations**, indépendamment des statuts ultérieurs.

## Services

| Service | URL locale | Rôle |
|---|---|---|
| Frontend | [localhost:5173](http://localhost:5173) | React, thème orange/bleu |
| Gateway | [localhost:8888](http://localhost:8888/actuator/health) | Routes Eureka, JWT, CORS |
| Customer | [localhost:8081](http://localhost:8081/swagger-ui.html) | Clients CQRS |
| Inventory | [localhost:8082](http://localhost:8082/swagger-ui.html) | Catalogue et stock |
| Order | [localhost:8083](http://localhost:8083/swagger-ui.html) | Commandes, saga, outbox |
| Analytics | [localhost:8084](http://localhost:8084/swagger-ui.html) | Kafka Streams, REST, SSE |
| Keycloak | [localhost:8080](http://localhost:8080) | Realm sdia |
| Axon Server | [localhost:8024](http://localhost:8024) | Event store ; gRPC :8124 |
| Eureka | [localhost:8761](http://localhost:8761) | Registre |
| Config | [localhost:9999](http://localhost:9999/customer-service/default) | Configuration native |
| MySQL | localhost:3306 | Une base et un utilisateur par service |
| Kafka | localhost:9092 | KRaft ; adresse interne kafka:29092 |

Les ports publiés sont liés à **127.0.0.1**. Les identifiants de Compose sont ceux de cette démonstration locale. Le JSON Keycloak est importé à la première création ; une modification du fichier n'écrase pas un realm existant.

## Construire et tester

```sh
mvn -q verify
cd frontend
npm ci --no-audit --no-fund
npm run build
cd ..
python scripts/smoke.py --stage all
```

Ces commandes locales nécessitent Java 17, Maven 3.9+, Node 22+ et Python 3. Docker construit sans Java/Node sur l'hôte. Sur Windows, arrêter les JVM de ce projet avant de remplacer leurs JAR avec Maven.

Les tests couvrent le replay, l'idempotence du stock, les transitions, les compensations, les montants, les doublons et les frontières des fenêtres. Le smoke test utilise réellement Axon, MySQL, Keycloak, Kafka et la gateway. Résultats : [docs/verification.md](docs/verification.md).

Développement hors conteneurs : `docker compose up -d mysql axonserver kafka keycloak`, puis les JAR Config et Eureka, les quatre services métier/analytics et la gateway. Les valeurs par défaut ciblent localhost. Lancer `npm run dev` dans frontend. Ne pas lancer les JVM et conteneurs aux mêmes ports simultanément.

## Organisation

- `common/` : contrats immuables, règles, JWT et erreurs.
- `customer-service/`, `inventory-service/`, `order-service/` : packages `command` et `query`.
- `analytics-service/` : fenêtres, dédoublonnage durable, state store, SSE.
- `config-service/`, `discovery-service/`, `gateway-service/` : services techniques.
- `frontend/` : React responsive, jetons en mémoire.
- `infra/`, `keycloak/`, `config-repo/` : infrastructure.
- `docs/` : [architecture](docs/architecture.md), [classes](docs/class-diagram.md), [rapport](docs/rapport.md).
- [requests.http](requests.http) : requêtes exécutables et variables de réponses.
- [HANDOFF.md](HANDOFF.md) : reprise, décisions, validations et push.

## Choix et limites

Versions : Java 17, Spring Boot **3.2.12**, Spring Cloud **2023.0.3**, Axon Framework **4.9.4**, Axon Server **2024.1.4**, Kafka broker **3.9.1**, MySQL **8.4.3**, Keycloak **26.0.7**.

Les agrégats vivent dans Axon et les projections dans MySQL. Les erreurs de projection font échouer le traitement pour permettre une reprise. L'outbox publie au moins une fois ; les analytics dédoublonnent par eventId. Kafka Streams utilise `exactly_once_v2`, des fenêtres de temps d'événement de **5 secondes**, une grâce d'un jour et une rétention de fenêtres de deux jours.

Le tableau affiche cinq minutes par défaut et une heure au maximum. Le magasin de dédoublonnage conserve tous les eventId pendant la durée de vie de l'application : une rétention serait nécessaire pour un usage prolongé. La démonstration est mono-instance, avec un broker et une réplique.

Le navigateur utilise le code d'autorisation avec **PKCE S256**. Le client `sdia-dev-cli` autorise le password grant pour les tests locaux uniquement. Les API vérifient signature, expiration, issuer et audience `sdia-api`. ADMIN gère le catalogue et l'exécution ; CLIENT accède à son profil et à ses commandes.

## Reprise et Git

Branche main : [mustapha005/-Examen-blan](https://github.com/mustapha005/-Examen-blan). Lire HANDOFF avant de reprendre. `scripts/checkpoint.py` actualise le suivi, contrôle le délai depuis le dernier push et pousse chaque étape terminée, sans force-push.
