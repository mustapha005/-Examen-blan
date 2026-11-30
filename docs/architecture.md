# Architecture technique

**Mustapha Aarab — Master SDIA, ENSET Mohammedia / Casablanca, UH2C**<br/>
Examen Systèmes Distribués — Pr Mohamed YOUSSFI

```mermaid
flowchart TB
    User[Utilisateur] --> UI[React + TypeScript :5173]
    UI <-->|OIDC code + PKCE| KC[Keycloak :8080]
    UI -->|Bearer JWT / REST / SSE| GW[Spring Cloud Gateway :8888]
    GW -->|JWT + rôles| CS
    GW -->|JWT + rôles| IS
    GW -->|JWT + rôles| OS
    GW -->|JWT + rôles| AN[Analytics :8084<br/>Kafka Streams + REST + SSE]
    subgraph CS[Customer-Service :8081]
      CC[command<br/>Aggregate + CommandGateway] --> CQ[query<br/>Projection + JPA + REST]
    end
    subgraph IS[Inventory-Service :8082]
      IC[command<br/>Category / Product aggregates] --> IQ[query<br/>Category / Product projections]
    end
    subgraph OS[Order-Service :8083]
      OC[command<br/>Order aggregate + stock saga] --> OQ[query<br/>Order projection + Kafka outbox]
    end
    CC <--> AX[Axon Server :8024 / :8124<br/>Event store + command / event bus]
    IC <--> AX
    OC <--> AX
    AX --> CQ
    AX --> IQ
    AX --> OQ
    CQ --> CDB[(MySQL customer_db)]
    IQ --> IDB[(MySQL inventory_db)]
    OQ --> ODB[(MySQL order_db)]
    OQ -->|Outbox, retry, eventId| K[Kafka KRaft :9092<br/>orders.created.v1]
    K --> AN
    AN --> WIN[(State store<br/>5-second tumbling windows)]
    CFG[Config Service :9999] --> REPO[config-repo / native]
    CFG -.-> CS
    CFG -.-> IS
    CFG -.-> OS
    CFG -.-> AN
    CFG -.-> GW
    EU[Eureka :8761] -. discovery .-> GW
    CS -. registration .-> EU
    IS -. registration .-> EU
    OS -. registration .-> EU
    AN -. registration .-> EU
    KC --> KDB[(MySQL keycloak_db)]
```

## Décisions

- Java 17, Spring Boot 3.2.12, Spring Cloud 2023.0.3, Axon Framework 4.9.4. Les versions restent dans les séries demandées par le sujet. Elles sont épinglées dans le POM parent.
- Un exécutable par micro-service fonctionnel ; les packages `command` et `query` ne partagent pas de modèle de persistance. Les agrégats sont reconstruits depuis Axon Server, les vues sont des tables MySQL. `common` contient seulement les contrats et les composants transversaux.
- Les écritures passent par `CommandGateway`. Les `EventSourcingHandler` changent exclusivement l'état des agrégats. Les `EventHandler` transactionnels alimentent les vues. La réponse d'une commande confirme l'écriture de l'événement ; la vue devient visible après un court délai.
- Une saga durable coordonne l'activation. Chaque ligne réserve son stock avec une clé idempotente. En cas de refus, les réservations acceptées sont compensées ; la commande reste CREATED et peut être retentée. Un abandon après activation restitue les stocks. Une commande ne peut être préparée tant que l'activation n'est pas confirmée.
- L'Order-Service valide les références par les API de lecture avant la création, avec le JWT de l'appelant. Le prix est pris dans le catalogue ; la remise est un taux dans [0, 1). Le montant est calculé en `BigDecimal` et arrondi à deux décimales.
- Un outbox SQL créé dans la transaction de projection publie les créations de commandes dans Kafka. La publication est au moins une fois ; les analytics dédoublonnent par identifiant d'événement et utilisent des fenêtres de temps d'événement de 5 secondes. Le tableau de bord indique les fenêtres provisoires.
- Le navigateur utilise un client OIDC public avec PKCE. Gateway et services vérifient signature, expiration, issuer et audience du JWT. ADMIN gère le catalogue et les changements de statut ; CLIENT consulte et crée des commandes liées à son profil client.
- Docker Compose fournit un réseau commun, des volumes durables et des dépendances avec contrôles de santé. Les ports publiés sont liés à 127.0.0.1 pour cette démonstration locale.

## Sources de compatibilité

- [Spring Boot 3.2.12 / Java 17](https://docs.spring.io/spring-boot/docs/3.2.x/reference/html/getting-started.html)
- [Spring Cloud, tableau des versions compatibles](https://spring.io/projects/spring-cloud/)
- [Axon, intégration Spring Boot](https://docs.axoniq.io/axon-framework-reference/development/spring-boot-integration/)
- [Kafka 3.9, démarrage KRaft](https://kafka.apache.org/39/getting-started/quickstart/)
- [Axon Server, Docker et initialisation standalone](https://docs.axoniq.io/axon-server-installation/developer/docker/)
