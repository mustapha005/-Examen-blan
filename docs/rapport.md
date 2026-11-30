<div align="center">

# Examen Systèmes Distribués

## Gestion distribuée des commandes

### Event Sourcing · CQRS · Micro-services

**Réalisé par : Mustapha Aarab**

**Master SDIA**<br/>
Systèmes Distribués et Intelligence Artificielle

**ENSET Mohammedia / Casablanca**<br/>
Université Hassan II — UH2C

**Enseignant : Pr Mohamed YOUSSFI**

**30 novembre 2026**

</div>

---

## Présentation

L'application gère les clients, les catégories, les produits et les commandes. Les écritures produisent des événements conservés dans Axon Server. Des projections mettent à jour les tables de lecture MySQL. La réservation de stock est coordonnée par une saga ; Kafka Streams calcule le nombre et le montant des créations de commandes sur des fenêtres de cinq secondes.

Le code est organisé dans un monorepo Maven, avec un frontend React et un déploiement Docker Compose.

## 1. Architecture technique

```mermaid
flowchart TB
  UI[React / TypeScript] -->|JWT / REST / SSE| GW[Gateway]
  UI <-->|OIDC + PKCE| KC[Keycloak]
  GW --> C[Customer command / query]
  GW --> I[Inventory command / query]
  GW --> O[Order command / query + saga]
  GW --> A[Analytics REST / SSE]
  C <--> AX[Axon Server]
  I <--> AX
  O <--> AX
  C --> D[(MySQL : bases séparées)]
  I --> D
  O --> D
  O -->|Outbox| K[Kafka KRaft]
  K --> A
  A --> W[(Fenêtres de 5 secondes)]
  CFG[Config Service / config-repo] -.-> C
  CFG -.-> I
  CFG -.-> O
  E[Eureka] -. discovery .-> GW
```

L'architecture détaillée, les ports et les sources de compatibilité figurent dans [architecture.md](architecture.md). Chaque service métier sépare les packages `command` et `query`. Les agrégats n'utilisent pas les entités JPA des vues. Les services ne partagent aucune association JPA entre leurs bases.

## 2. Diagramme de classes global

```mermaid
classDiagram
  class Customer {
    String id
    String name
    String address
    String email
    String phone
  }
  class Category {
    String id
    String name
    String description
  }
  class Product {
    String id
    String name
    BigDecimal price
    int stockQuantity
    ProductState state
  }
  class Order {
    String id
    Instant orderDate
    LocalDate deliveryDate
    String deliveryAddress
    OrderStatus status
    BigDecimal total
  }
  class OrderLine {
    String id
    int quantity
    BigDecimal unitPrice
    BigDecimal discount
    BigDecimal lineTotal
  }
  Category "1" <-- "*" Product
  Customer "1" <-- "*" Order
  Order "1" *-- "*" OrderLine
  Product "1" <-- "*" OrderLine
```

Le [diagramme complet](class-diagram.md) ajoute les agrégats Axon, les vues, les contrats et la saga. Les commandes/événements sont des records immuables regroupés dans `common/Contracts.java`.

## 3. Déploiement d'Axon Server et Kafka

Compose démarre Axon Server 2024.1.4 en mode standalone et Kafka 3.9.1 en mode KRaft. Axon expose le tableau de bord sur 8024 et le protocole gRPC sur 8124. Kafka annonce localhost:9092 aux clients locaux et kafka:29092 aux conteneurs.

Les données Axon, Kafka et MySQL sont conservées dans des volumes nommés. Les healthchecks attendent leur disponibilité. MySQL 8.4.3 initialise quatre bases et quatre utilisateurs distincts.

```sh
docker compose up -d --wait --wait-timeout 900 mysql axonserver kafka keycloak
docker compose ps
python scripts/smoke.py --stage infra
```

## 4. Customer-Service

`CreateCustomer` et `UpdateCustomer` sont traitées par `CustomerAggregate`. Les événements `CustomerCreated` et `CustomerUpdated` alimentent `customer_view`. L'API valide les coordonnées et renvoie un identifiant de commande avec HTTP 202.

ADMIN peut créer et consulter les clients. CLIENT crée son profil via `POST /api/customers/me` ; son identifiant est dérivé du sujet OIDC. Les lectures et mises à jour d'un autre profil sont refusées.

| Opération | Route |
|---|---|
| Créer / lister | POST / GET `/api/customers` |
| Lire / mettre à jour | GET / PUT `/api/customers/{id}` |
| Créer / lire son profil | POST / GET `/api/customers/me` |

## 5. Inventory-Service

Les catégories et produits possèdent chacun un agrégat et une projection. Le catalogue contient le prix, le stock disponible, la catégorie et les états AVAILABLE, OUT_OF_STOCK, IN_PRODUCTION et DISCONTINUED.

Les commandes internes de réservation ciblent l'agrégat produit : elles sont sérialisées par Axon et empêchent le stock négatif. Une clé d'activation rend les réservations et libérations idempotentes. La rupture est calculée lorsque le stock atteint zéro.

| Opération | Route |
|---|---|
| Créer / lister les catégories | POST / GET `/api/categories` |
| Lire une catégorie | GET `/api/categories/{id}` |
| Créer / lister / filtrer les produits | POST / GET `/api/products?categoryId=…` |
| Lire un produit | GET `/api/products/{id}` |
| Ajouter du stock | POST `/api/products/{id}/restock` |
| Modifier l'état | PUT `/api/products/{id}/state` |

Les écritures du catalogue sont réservées à ADMIN ; les deux rôles peuvent le consulter.

## 6. Order-Service

À la création, le service vérifie l'accès au client et lit chaque produit avec le JWT de l'appelant. Le prix est celui du catalogue. Le montant d'une ligne vaut `quantité × prix × (1 − remise)`, arrondi à deux décimales avec BigDecimal. Chaque produit apparaît une seule fois par commande.

```mermaid
stateDiagram-v2
  [*] --> CREATED
  CREATED --> ACTIVATED: Réservations confirmées
  CREATED --> CREATED: Refus / compensation
  CREATED --> ABANDONED
  ACTIVATED --> ABANDONED: Restitution du stock
  ACTIVATED --> IN_PREPARATION
  IN_PREPARATION --> SHIPPED
  SHIPPED --> DELIVERED
```

La saga persistée collecte un résultat par produit. Après un refus, elle attend les réponses restantes avant de compenser les réservations acceptées. Un abandon pendant l'activation est refusé. Après confirmation, ADMIN peut préparer, expédier et livrer ; CLIENT peut activer ou abandonner ses propres commandes.

| Opération | Route |
|---|---|
| Créer / lister | POST / GET `/api/orders` |
| Consulter | GET `/api/orders/{id}` |
| Demander l'activation | POST `/api/orders/{id}/activate` |
| Abandonner | POST `/api/orders/{id}/abandon` |
| Changer de statut | PUT `/api/orders/{id}/status` |

## 7. Services techniques

Config Service expose les fichiers natifs de `config-repo` sur 9999. Les clients importent la configuration au démarrage ; leurs fichiers locaux fournissent des valeurs par défaut.

Eureka, sur 8761, reçoit les enregistrements des services. Gateway, sur 8888, utilise les routes `lb://customer-service`, `lb://inventory-service`, `lb://order-service` et `lb://analytics-service`. Elle vérifie les JWT et autorise les requêtes CORS du frontend. Les services vérifient également les jetons sur leurs API directes.

Swagger UI et les contrôles de santé facilitent l'examen des interfaces.

## 8. Analyse en temps réel avec Kafka Streams

La projection d'une création de commande écrit une ligne d'outbox dans la même transaction MySQL. Un publieur transmet le message à `orders.created.v1`, avec nouvelle tentative si Kafka est indisponible. La clé eventId permet le dédoublonnage durable.

La topologie utilise le temps d'événement `occurredAt`, des fenêtres tumbling non chevauchantes de **5 secondes**, le nombre de commandes et la somme BigDecimal des montants. Une grâce d'un jour accepte les messages retardés ; le traitement Kafka utilise `exactly_once_v2`. Les fenêtres récentes sont indiquées comme provisoires.

| Interface | Usage |
|---|---|
| GET `/api/analytics/windows?limit=60` | Fenêtres et montants, zéros inclus |
| GET `/api/analytics/status` | État du moteur Streams |
| GET `/api/analytics/stream` | SSE authentifié, actualisation chaque seconde |

Les résultats REST proviennent du magasin de fenêtres persistant, restaurable depuis Kafka. Un indicateur de santé empêche de déclarer le service prêt si Streams est en erreur. Les créations sont comptées même si les commandes sont abandonnées ensuite.

## 9. Frontend React

L'interface React 18 / Vite / TypeScript propose la gestion des clients, des catégories et produits, la création de commandes à plusieurs lignes, leur détail et les transitions autorisées. Le tableau de bord ADMIN affiche les fenêtres avec une série bleue pour le nombre et une série orange pour le montant.

Le thème centralise les couleurs #1E5AA8, #0B2A4A, #FF7A00 et #F5F8FC en variables CSS. Les tableaux défilent sur petit écran, le menu devient mobile et les formulaires maintiennent le focus clavier. Les notifications distinguent l'acceptation d'une écriture de la mise à jour de sa projection.

## 10. OAuth2 / OIDC avec Keycloak

Le realm `sdia` est préconfiguré dans `keycloak/realm-export.json`. Le client public `sdia-frontend` utilise le code d'autorisation avec PKCE S256. L'audience des API est `sdia-api`.

Deux utilisateurs sont fournis : **admin/admin**, rôles ADMIN et CLIENT ; **client/client**, rôle CLIENT. Le client supplémentaire `sdia-dev-cli` sert aux tests locaux. Les jetons restent en mémoire dans le navigateur. Gateway et services vérifient signature, expiration, issuer et audience ; les règles métier contrôlent ensuite les rôles et l'appartenance des ressources.

## 11. Déploiement Docker Compose et validation

Chaque exécutable possède un Dockerfile multi-stage. Les bases des images Java et frontend sont épinglées par digest. Les services disposent de healthchecks, de limites mémoire, d'un réseau commun et de dépendances conditionnées à l'état healthy.

```sh
docker compose up --build -d --wait --wait-timeout 900
python scripts/smoke.py --stage all
mvn -q verify
cd frontend
npm ci --no-audit --no-fund
npm run build
```

L'interface se trouve sur [localhost:5173](http://localhost:5173), la gateway sur [localhost:8888](http://localhost:8888/actuator/health). Les ports et commandes de développement sont détaillés dans le [README](../README.md). Les contrôles réellement exécutés et leurs résultats figurent dans [verification.md](verification.md).

## Emplacements des captures

Ces emplacements sont prévus pour compléter le dossier de remise ; ils ne sont pas présentés comme des captures déjà réalisées.

- **Capture A** : tableau de bord Axon Server et services connectés.
- **Capture B** : registre Eureka avec les micro-services.
- **Capture C** : connexion Keycloak et tableau de bord ADMIN.
- **Capture D** : catalogue avec stock avant/après activation.
- **Capture E** : commande livrée et historique des statuts.
- **Capture F** : refus de stock et compensation.
- **Capture G** : courbe et tableau des fenêtres Kafka de cinq secondes.
- **Capture H** : `docker compose ps` avec les conteneurs healthy.

## Limites du périmètre

Le déploiement vise une démonstration locale mono-instance : Kafka n'a qu'une réplique et aucune haute disponibilité n'est revendiquée. Les lectures sont éventuellement cohérentes. Le magasin de dédoublonnage conserve les identifiants sans rétention automatique ; un usage prolongé demanderait une politique adaptée. Les identifiants fournis sont des valeurs de développement.

## Références

- Sujet fourni : *Examen Systèmes Distribués*, ENSET / UH2C, Pr Mohamed YOUSSFI, questions 1 à 11.
- [Documentation et sources de compatibilité](architecture.md#sources-de-compatibilité).
- [Code source — mustapha005/-Examen-blan](https://github.com/mustapha005/-Examen-blan).
