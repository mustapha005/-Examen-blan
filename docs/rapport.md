# Gestion distribuée des commandes

**Examen Systèmes Distribués — Rapport illustré**

**Mustapha Aarab · Master SDIA**<br/>
ENSET Mohammedia / Casablanca · Université Hassan II — UH2C<br/>
Pr Mohamed YOUSSFI · 30 novembre 2026

[Version Word](rapport-complet.docx) · [Version PDF](rapport-complet.pdf)


## Présentation du projet


### Résumé

SDIA Orders est une application de gestion des clients, du catalogue et des commandes. Son architecture sépare le traitement des écritures et les modèles de lecture selon CQRS. Les agrégats métier conservent leur historique sous forme d’événements dans Axon Server ; des projections alimentent les vues MySQL utilisées par les API et l’interface React.

L’activation d’une commande coordonne plusieurs produits au moyen d’une saga persistée. La commande n’est activée qu’après confirmation de toutes les réservations. Un refus déclenche la restitution des réservations déjà acceptées. Les créations de commandes sont ensuite transmises à Kafka par une outbox transactionnelle, puis agrégées dans des fenêtres de cinq secondes par Kafka Streams.

Le système inclut l’authentification Keycloak, les rôles ADMIN et CLIENT, une gateway, la découverte Eureka, un service de configuration et un déploiement Docker Compose. Le rapport décrit la réalisation correspondant aux onze questions techniques et présente les résultats réellement obtenus.


### Objectifs et périmètre

- Mettre en œuvre Event Sourcing et CQRS avec des agrégats, des commandes, des événements et des projections distincts.
- Préserver les règles de stock et le cycle de vie des commandes malgré des échanges asynchrones entre services.
- Afficher des indicateurs actualisés en direct et contrôler les accès par rôle et par propriétaire.
- Fournir un déploiement local reproductible, des tests exécutés et des preuves visuelles lisibles.

### Lecture des preuves

Les captures proviennent de l’application et des consoles effectivement exécutées le 30 novembre 2026. Atlas Tech et les produits associés constituent des données fictives de démonstration. Les schémas expliquent la structure du code ; ils sont identifiés séparément des captures d’écran. Les résultats détaillés sont conservés dans docs/verification.md et dans les relevés JSON et texte du dépôt.

| Élément vérifié | Résultat observé |
|---|---|
| Tests Maven | 27 tests ; 0 échec ; 0 erreur |
| Déploiement Compose | 12 conteneurs déclarés healthy |
| Commande illustrée | 1 007,20 MAD ; état final DELIVERED |
| Refus de stock | Compensation terminée ; commande conservée CREATED |


### Correspondance avec les onze questions

Le tableau ci-dessous situe chaque question du sujet dans le rapport et indique le code correspondant dans le dépôt. Les listings repris dans les sections suivantes sont des extraits réels de ces fichiers, abrégés pour la lecture mais non réécrits.

| Question du sujet | Section | Code principal dans le dépôt |
|---|---|---|
| 1. Architecture technique | 1 | docs/architecture.md |
| 2. Diagramme de classe global | 2 et 2.1 | docs/class-diagram.md ; common/Contracts.java |
| 3. Déployer Axon Server / Kafka | 3 | docker-compose.yml ; infra/mysql/init.sql |
| 4. Customer-Service | 4 | customer-service/src |
| 5. Inventory-Service | 5 et 5.1 | inventory-service/src |
| 6. Order-Service | 6 à 6.4 | order-service/src |
| 7. Gateway, Discovery, Config | 7 | gateway-service/ ; discovery-service/ ; config-service/ |
| 8. Analytics Kafka Streams 5 s | 8 et 8.1 | analytics-service/src |
| 9. Frontend React | 9 à 9.2 | frontend/ |
| 10. OAuth2 / OIDC Keycloak | 10 et 10.1 | common/ApiSecurity.java ; keycloak/realm-export.json |
| 11. docker-compose.yml | 11 et 11.1 | docker-compose.yml ; Dockerfile de chaque service |


## Sommaire

Les onze parties suivent l’ordre du sujet. Les annexes regroupent les commandes de lancement, les principales routes HTTP, les fichiers de preuve et les références techniques.


## 1. Architecture technique

Le navigateur utilise une interface React et un client OIDC public. Après connexion, ses requêtes REST et SSE passent par Spring Cloud Gateway. Celle-ci valide le JWT et résout les services grâce à Eureka. Customer, Inventory et Order possèdent chacun un côté command et un côté query dans des packages distincts.

![Schéma de l’architecture réalisée : accès, services métier, persistance et analytics.](figures/architecture.png)

*Figure 1 — Schéma de l’architecture réalisée : accès, services métier, persistance et analytics.*

Axon Server assure le stockage des événements et les échanges Axon. Les projections métier utilisent MySQL, qui héberge aussi les données techniques de suivi, de saga et d’outbox. Les agrégats n’utilisent pas les entités JPA des vues comme état de référence. Des bases et des utilisateurs séparés sont prévus pour les trois services métier et pour Keycloak.

Le flux analytique part de l’outbox Order vers Kafka, puis Kafka Streams. Il ne remplace pas le journal d’événements Axon. Config Service centralise les paramètres, tandis que le registre Eureka permet la découverte. Cette séparation rend les responsabilités visibles sans imposer une transaction distribuée globale.


## 2. Modèle de domaine et classes

Un client possède plusieurs commandes. Chaque commande contient au moins une ligne référençant un produit. Un produit appartient à une catégorie. Les références entre services sont transportées comme identifiants ; aucune association JPA ne relie les bases de services différents.

![Classes du domaine et cardinalités principales ; les modèles de lecture reprennent les données utiles aux consultations.](figures/classes-domaine.png)

*Figure 2 — Classes du domaine et cardinalités principales ; les modèles de lecture reprennent les données utiles aux consultations.*


### Conformité du modèle au sujet

Chaque entité demandée par l’énoncé est réalisée avec les attributs attendus. Les quatre états de produit et les six statuts de commande du sujet sont repris sans omission ; les champs supplémentaires servent au contrôle d’accès ou conservent les valeurs historiques.

| Entité | Attributs demandés par le sujet | Réalisation |
|---|---|---|
| Client | id, nom, adresse, mail, téléphone | CustomerView ; ownerSubject ajouté pour le lien OIDC |
| Catégorie | id, nom, description | CategoryView |
| Produit | id, nom, prix, quantité, état | ProductView ; ProductState à quatre valeurs |
| États produit | Disponible, Rupture, Production, Abandon | AVAILABLE, OUT_OF_STOCK, IN_PRODUCTION, DISCONTINUED |
| Commande | id, date, date livraison, adresse, statut | OrderView ; total conservé |
| Statuts commande | Créé, Activée, Abandonnée, en Préparation, expédiée, livrée | CREATED, ACTIVATED, ABANDONED, IN_PREPARATION, SHIPPED, DELIVERED |
| Ligne de commande | id, quantité, prix unitaire, remise | OrderLineView ; productName et lineTotal figés |


### Organisation du code

CustomerAggregate, CategoryAggregate, ProductAggregate et OrderAggregate traitent les commandes. Leurs EventSourcingHandler reconstruisent l’état uniquement depuis les événements. Les EventHandler des projections mettent à jour les vues de lecture dans une transaction locale. Le module common contient les contrats immuables et les règles transversales.

Le prix et le libellé du produit sont copiés dans la ligne au moment de la création. La commande garde ainsi son montant historique si le catalogue évolue. Le champ ownerSubject du profil client relie les accès CLIENT au sujet OIDC. Le diagramme détaillé des commandes, événements, DTO, vues et de la saga est fourni dans docs/class-diagram.md.


### 2.1. Agrégats, contrats et projections

Le modèle d’implémentation distingue les agrégats Axon et les vues JPA. Les événements alimentent les projections ; ils ne sont pas des entités JPA. Les entrées HTTP sont validées avant l’envoi des commandes immuables définies dans common/Contracts.java.

![Classes d’implémentation CQRS, événements de projection, saga et chaîne analytique.](figures/classes-cqrs.png)

*Figure 3 — Classes d’implémentation CQRS, événements de projection, saga et chaîne analytique.*

| Agrégat | Commandes principales |
|---|---|
| Customer / Category | CreateCustomer, UpdateCustomer ; CreateCategory |
| Product | CreateProduct, RestockProduct, ChangeProductState, ReserveProduct, ReleaseProduct |
| Order | CreateOrder, RequestOrderActivation, ConfirmOrderActivation, RejectOrderActivation, ChangeOrderStatus |

OrderInput et LineInput décrivent l’entrée HTTP ; Line porte les valeurs historiques de la ligne. CommandReceipt retourne l’identifiant accepté. OrderCreatedMessage transporte eventId, orderId, occurredAt et total vers Kafka ; WindowResult expose start, end, count et total aux consultations analytiques.


## 3. Infrastructure Axon, Kafka et MySQL

Axon Server 2024.1.4 fonctionne en mode standalone. Son interface est publiée sur le port 8024 et sa connexion gRPC sur 8124. La console montre les connexions des trois services métier qui exécutent les agrégats, projections et gestionnaires de commandes.

![Console Axon Server : connexions Customer, Inventory et Order sur l’instance locale.](captures/03-axon-server.jpg)

*Figure 4 — Console Axon Server : connexions Customer, Inventory et Order sur l’instance locale.*

| Composant | Configuration du projet |
|---|---|
| Kafka 3.9.1 | Mode KRaft ; aucun ZooKeeper ; topic orders.created.v1 |
| Adresses Kafka | localhost:9092 pour l’hôte ; kafka:29092 dans Compose |
| MySQL 8.4.3 | customer_db, inventory_db, order_db et keycloak_db |
| Durabilité locale | Volumes nommés pour MySQL, Axon et Kafka ; Keycloak persiste dans MySQL |

```text
$ docker compose exec kafka /opt/kafka/bin/kafka-topics.sh \
        --bootstrap-server localhost:29092 --list

__consumer_offsets
__transaction_state
orders.created.v1                                     <- topic métier
sdia-order-analytics-v1-order-windows-changelog       <- état Kafka Streams
sdia-order-analytics-v1-order-windows-repartition
sdia-order-analytics-v1-seen-order-events-changelog   <- magasin de dédoublonnage

$ ... kafka-topics.sh --describe --topic orders.created.v1

Topic: orders.created.v1   PartitionCount: 1   ReplicationFactor: 1
Configs: retention.ms=604800000

$ ... kafka-get-offsets.sh --topic orders.created.v1

orders.created.v1:0:10
```

*Listing 1 — Broker Kafka en service : topic métier, topics internes de Kafka Streams et messages publiés.*

Ce relevé a été pris sur le broker en fonctionnement. Le topic orders.created.v1 reçoit les créations transmises par l’outbox ; son offset final de 10 correspond aux dix commandes créées dans l’environnement de démonstration. Les trois topics préfixés sdia-order-analytics-v1 sont créés par Kafka Streams : ils sauvegardent les fenêtres et le magasin de dédoublonnage décrits à la section 8, ce qui rend ces magasins restaurables après un redémarrage.

Les contrôles de santé conditionnent le démarrage des services dépendants. La console Axon indique explicitement que l’authentification et TLS internes sont désactivés dans cette démonstration locale. La protection JWT des API ne remplace pas le durcissement de ces canaux techniques pour un déploiement de production.


## 4. Customer-Service

Le service reçoit CreateCustomer et UpdateCustomer via CommandGateway. CustomerCreated et CustomerUpdated décrivent les faits persistés ; la projection met à jour customer_view. Les données sont validées à la frontière des commandes, notamment le nom et la forme de l’adresse électronique.

![Liste des clients dans l’interface ADMIN ; Atlas Tech sert au scénario illustré.](captures/07-clients.jpg)

*Figure 5 — Liste des clients dans l’interface ADMIN ; Atlas Tech sert au scénario illustré.*

Les deux extraits suivants montrent la séparation effective des deux côtés du micro-service. L’agrégat décide et publie un fait ; il ne touche aucune table. La projection consomme ce fait et met à jour la vue de lecture dans une transaction locale.

```java
@Aggregate
public class CustomerAggregate {
    @AggregateIdentifier private String id;
    private String name; private String address; private String email; private String phone;

    protected CustomerAggregate() {}

    @CommandHandler                                   // côté commande : décide
    public CustomerAggregate(CreateCustomer cmd) {
        validate(cmd.name(), cmd.address(), cmd.email(), cmd.phone());
        apply(new CustomerCreated(Rules.text(cmd.id(), "Id"), cmd.name(), cmd.address(),
                cmd.email(), cmd.phone(), cmd.ownerSubject()));
    }

    @EventSourcingHandler                             // état reconstruit depuis les événements
    public void on(CustomerCreated event) {
        id = event.id(); name = event.name(); address = event.address();
        email = event.email(); phone = event.phone();
    }

    private static void validate(String name, String address, String email, String phone) {
        Rules.text(name, "Name"); Rules.text(address, "Address"); Rules.text(phone, "Phone");
        Rules.require(Rules.text(email, "Email").matches("[^\\s@]+@[^\\s@]+\\.[^\\s@]+"),
                "Invalid email");
    }
}
```

*Listing 2 — Agrégat Customer : validation, publication et reconstruction par événements.*

```java
@Component @RequiredArgsConstructor @Transactional @ProcessingGroup("customer-projection")
public class CustomerProjection {
    private final CustomerRepository customers;

    @EventHandler                                     // côté query : alimente customer_view
    public void on(CustomerCreated event) {
        CustomerView view = new CustomerView();
        view.setId(event.id()); view.setName(event.name()); view.setAddress(event.address());
        view.setEmail(event.email()); view.setPhone(event.phone());
        view.setOwnerSubject(event.ownerSubject());
        customers.save(view);
    }
}
```

*Listing 3 — Projection Customer : mise à jour de la vue de lecture.*

| Opération | Route HTTP |
|---|---|
| Créer / lister | POST / GET /api/customers |
| Consulter / modifier | GET / PUT /api/customers/{id} |
| Créer / lire son profil | POST / GET /api/customers/me |

ADMIN gère les clients. CLIENT crée et consulte son propre profil ; son identifiant est dérivé du sujet du JWT. Un contrôle de propriété interdit la consultation ou la modification d’un profil tiers. Une écriture répond 202 Accepted : l’événement est enregistré, puis la projection devient visible de façon asynchrone.


## 5. Inventory-Service : catalogue

Inventory regroupe les agrégats Category et Product ainsi que leurs projections. Le catalogue expose le prix, la quantité disponible, la catégorie et l’état du produit. L’interface permet de filtrer les produits par catégorie et de réapprovisionner le stock avec un compte ADMIN.

![Catalogue avant activation : 12 claviers K8, 2 écrans IPS et 20 souris M2.](captures/08-catalogue-avant.jpg)

*Figure 6 — Catalogue avant activation : 12 claviers K8, 2 écrans IPS et 20 souris M2.*

| État | Signification dans le domaine |
|---|---|
| AVAILABLE | Produit disponible à la commande, avec stock positif |
| OUT_OF_STOCK | Stock épuisé ; indisponible à la réservation |
| IN_PRODUCTION | Produit en production ; non commandable |
| DISCONTINUED | Produit retiré du catalogue actif |

Les écritures du catalogue sont réservées à ADMIN. Les deux rôles peuvent consulter les catégories et les produits. La validation empêche un prix négatif et vérifie la cohérence entre stock et état. Les réservations internes passent par les agrégats produits, plutôt que par une mise à jour directe des tables de lecture.


### 5.1. Réservation et cohérence du stock

Une réservation porte un identifiant d’activation et une quantité. Axon sérialise les commandes ciblant un même agrégat produit ; la décision de réservation se prend sur son état reconstruit. Une répétition de la même réservation ou de la même libération ne modifie pas une seconde fois le stock.

![Catalogue après activation réussie de la commande #751CC07E.](captures/11-catalogue-apres.jpg)

*Figure 7 — Catalogue après activation réussie de la commande #751CC07E.*

| Produit | Avant | Réservé | Après |
|---|---|---|---|
| Clavier mécanique K8 | 12 | 2 | 10 |
| Écran IPS 24 pouces | 2 | 0 | 2 |
| Souris sans fil M2 | 20 | 1 | 19 |

Le stock diminue pendant les réservations de la tentative d’activation ; sa réussite confirme leur maintien. La création seule ne réserve rien. Le scénario de refus présenté plus loin conserve les valeurs 10, 2 et 19 après compensation. Les tests vérifient aussi la protection contre la survente entre commandes distinctes et la restitution exacte de la quantité réservée.

```java
@CommandHandler
public void handle(ReserveProduct cmd) {
    Rules.require(cmd.quantity() > 0, "Reservation quantity must be positive");
    if (reservations.containsKey(cmd.activationId())) return;      // rejeu : sans effet
    if (released.contains(cmd.activationId()) || state != ProductState.AVAILABLE
            || stockQuantity < cmd.quantity()) {
        apply(new StockReservationRejected(id, cmd.activationId(), cmd.orderId(),
                "Product unavailable or insufficient stock"));
        return;
    }
    apply(new StockReserved(id, cmd.activationId(), cmd.orderId(), cmd.quantity()));
}

@EventSourcingHandler
public void on(StockReserved event) {
    reservations.put(event.activationId(), event.quantity());
    stockQuantity -= event.quantity();
    if (stockQuantity == 0) state = ProductState.OUT_OF_STOCK;
}

@EventSourcingHandler
public void on(StockReleased event) {                              // compensation
    reservations.remove(event.activationId());
    released.add(event.activationId());
    stockQuantity += event.quantity();
    if (state == ProductState.OUT_OF_STOCK && stockQuantity > 0) state = ProductState.AVAILABLE;
}
```

*Listing 4 — Agrégat Product : réservation idempotente et restitution du stock.*

La clé activationId rend l’opération idempotente : une réservation déjà enregistrée est ignorée, et une réservation dont la libération est déjà passée est refusée. L’état AVAILABLE ou OUT_OF_STOCK découle du stock recalculé, sans écriture directe dans la table de lecture.

Routes complémentaires : POST /api/products/{id}/restock pour ajouter du stock et PUT /api/products/{id}/state pour changer l’état. Les projections restent consultables via GET /api/products et le filtre categoryId.


## 6. Order-Service : création et montant

Lors d’une création, Order vérifie l’accès au client et consulte les produits avec le JWT de l’appelant. Le prix est lu dans le catalogue côté serveur. L’entrée API fournit le produit, la quantité et la remise ; elle ne permet pas d’imposer un prix ou un total arbitraire. Chaque produit ne peut apparaître qu’une fois dans une commande.

| Ligne | Calcul | Montant |
|---|---|---|
| 2 claviers K8, remise 10 % | 2 × 449 × (1 − 0,10) | 808,20 MAD |
| 1 souris M2, sans remise | 1 × 199 × (1 − 0) | 199,00 MAD |
| Total de la commande | 808,20 + 199,00 | 1 007,20 MAD |

![Commande #751CC07E créée pour Atlas Tech ; total calculé de 1 007,20 MAD.](captures/09-commande-creee.jpg)

*Figure 8 — Commande #751CC07E créée pour Atlas Tech ; total calculé de 1 007,20 MAD.*

La remise est un taux compris entre 0 inclus et 1 exclu dans l’API, affiché en pourcentage dans le formulaire. BigDecimal et un arrondi à deux décimales déterminent le montant de chaque ligne. La date de livraison ne peut précéder la date courante. Après création, la commande est CREATED et peut demander son activation.


### 6.1. Cycle de vie et activation

![Transitions autorisées du cycle de vie d’une commande.](figures/cycle-commande.png)

*Figure 9 — Transitions autorisées du cycle de vie d’une commande.*

La demande d’activation crée un identifiant de tentative et démarre la saga. activationPending distingue le traitement en cours d’un succès final. La commande devient ACTIVATED seulement lorsque toutes les lignes disposent d’une réservation confirmée. Une activation en cours ne peut pas être abandonnée.

![Activation confirmée de #751CC07E ; l’action Préparer devient disponible.](captures/10-commande-activee.jpg)

*Figure 10 — Activation confirmée de #751CC07E ; l’action Préparer devient disponible.*

Une réponse 202 confirme l’acceptation de la commande technique, pas l’achèvement de tous les échanges distribués. Le frontend recharge la projection et affiche les états d’attente. Les transitions logistiques IN_PREPARATION, SHIPPED puis DELIVERED sont réservées à ADMIN et doivent respecter cet ordre.


### 6.2. Exécution de la livraison

La commande illustrée a suivi dans l’interface les étapes activation, préparation, expédition puis livraison. Le détail final conserve les lignes et les prix d’origine. Le badge Livrée et l’absence d’action de transition indiquent que le parcours logistique est terminé.

![État final DELIVERED de la commande #751CC07E.](captures/12-commande-livree.jpg)

*Figure 11 — État final DELIVERED de la commande #751CC07E.*

| Action | Condition métier principale |
|---|---|
| Activer | CREATED ; aucune activation déjà en attente |
| Préparer | ACTIVATED ; rôle ADMIN |
| Expédier | IN_PREPARATION ; rôle ADMIN |
| Livrer | SHIPPED ; rôle ADMIN |
| Abandonner | CREATED ou ACTIVATED ; restitution si réservation confirmée |

```java
@CommandHandler
public void handle(ChangeOrderStatus cmd) {
    Rules.require(!activationPending, "Wait for stock reservation to finish");
    if (cmd.status() == OrderStatus.ABANDONED) {
        Rules.require(status == OrderStatus.CREATED || status == OrderStatus.ACTIVATED,
                "This order can no longer be abandoned");
        apply(new OrderAbandoned(id, activeActivationId, lines));  // déclenche la restitution
        return;
    }
    boolean valid = status == OrderStatus.ACTIVATED && cmd.status() == OrderStatus.IN_PREPARATION
            || status == OrderStatus.IN_PREPARATION && cmd.status() == OrderStatus.SHIPPED
            || status == OrderStatus.SHIPPED && cmd.status() == OrderStatus.DELIVERED;
    Rules.require(valid, "Invalid order status transition: " + status + " -> " + cmd.status());
    apply(new OrderStatusChanged(id, cmd.status()));
}
```

*Listing 5 — Agrégat Order : transitions autorisées imposées côté serveur.*

Les boutons reflètent les actions possibles, mais les règles sont également imposées dans l’agrégat et dans les API. Un appel HTTP direct ne peut donc pas sauter la préparation ni accorder à CLIENT une fonction logistique réservée à ADMIN.


### 6.3. Refus de stock observé

La seconde commande demande un clavier et trois écrans, alors que seuls deux écrans sont disponibles. Son montant théorique est de 449 + 3 × 1 899 = 6 146,00 MAD. La création est possible ; la disponibilité de toutes les lignes est décidée lors de l’activation par les agrégats produits.

![Refus d’activation de #34BE6D75 : stock insuffisant et réservations compensées.](captures/13-refus-stock.jpg)

*Figure 12 — Refus d’activation de #34BE6D75 : stock insuffisant et réservations compensées.*

Après le refus, la projection indique activationPending = false et renseigne activationFailure. La commande reste CREATED. Le clavier provisoirement réservé a été libéré : le stock observé reste 10 claviers, 2 écrans et 19 souris. L’application évite ainsi une activation partielle de la commande.

Une nouvelle tentative utilise un nouvel identifiant d’activation après correction du stock. Les confirmations tardives d’une ancienne tentative sont ignorées. Le test d’intégration couvre le réapprovisionnement et cette reprise ; les tests de saga couvrent également le cas où un succès arrive après un refus.


### 6.4. Saga et compensation

OrderStockSaga est persistée dans la base Order. Elle suit les résultats attendus pour chaque produit et les libérations à confirmer. En cas de rejet, elle attend encore les réponses des autres produits avant de terminer la compensation : une réservation tardivement acceptée doit elle aussi être libérée.

```java
@Saga @ProcessingGroup("order-stock-saga")
public class OrderStockSaga {
    private String orderId; private String activationId; private String failure;
    private Set<String> pending = new LinkedHashSet<>();
    private Set<String> reserved = new LinkedHashSet<>();
    @Autowired @JsonIgnore private transient CommandGateway commands;

    @StartSaga @SagaEventHandler(associationProperty = "id")
    public void on(OrderActivationRequested event) {
        orderId = event.id(); activationId = event.activationId();
        SagaLifecycle.associateWith("activationId", activationId);
        event.lines().forEach(line -> pending.add(line.productId()));
        for (Line line : event.lines())
            commands.sendAndWait(new ReserveProduct(line.productId(), activationId,
                    orderId, line.quantity()));
    }

    @SagaEventHandler(associationProperty = "activationId")
    public void on(StockReserved event) {
        if (!pending.remove(event.productId())) return;
        reserved.add(event.productId()); finishWhenReady();
    }

    @SagaEventHandler(associationProperty = "activationId")
    public void on(StockReservationRejected event) {
        if (!pending.remove(event.productId())) return;
        failure = event.reason(); finishWhenReady();
    }

    private void finishWhenReady() {
        if (!pending.isEmpty()) return;              // on attend TOUTES les réponses
        if (failure == null) {
            commands.sendAndWait(new ConfirmOrderActivation(orderId, activationId));
        } else {
            for (String productId : reserved)        // compensation des succès, même tardifs
                commands.sendAndWait(new ReleaseProduct(productId, activationId, orderId));
            commands.sendAndWait(new RejectOrderActivation(orderId, activationId, failure));
        }
        SagaLifecycle.end();
    }
}
```

*Listing 6 — Saga de stock : coordination des réservations et compensation.*

![Séquence explicative du refus : le succès tardif est pris en compte avant la fin de la compensation.](figures/saga-compensation.png)

*Figure 13 — Séquence explicative du refus : le succès tardif est pris en compte avant la fin de la compensation.*

Le schéma représente un ordre d’arrivée défavorable pris en charge par les tests. Il explique le mécanisme ; la capture précédente montre le résultat réellement observé du scénario de stock insuffisant. Les clés de réservation rendent les reprises idempotentes en cas de nouvelle livraison d’une commande ou d’un événement.

La saga fournit une coordination métier avec compensation, sans transaction atomique couvrant plusieurs bases. Un abandon après activation restitue les réservations. En revanche, les étapes de préparation et d’expédition ferment cette possibilité dans le périmètre retenu.


## 7. Configuration, découverte et gateway

Config Service expose config-repo en mode native sur 9999. Eureka reçoit les inscriptions ; la gateway résout les destinations lb://customer-service, lb://inventory-service, lb://order-service et lb://analytics-service. Les services conservent des valeurs locales de repli.

![Eureka : cinq applications enregistrées UP, dont la gateway et les quatre services fonctionnels.](captures/04-eureka.jpg)

*Figure 14 — Eureka : cinq applications enregistrées UP, dont la gateway et les quatre services fonctionnels.*

![Swagger UI d’Order-Service : commandes, requêtes et autorisation Bearer.](captures/05-swagger-orders.jpg)

*Figure 15 — Swagger UI d’Order-Service : commandes, requêtes et autorisation Bearer.*

Gateway contrôle le JWT et les origines CORS autorisées. Les API directes des services vérifient aussi le jeton. Les spécifications OpenAPI facilitent l’exploration des routes et sont incluses dans les vérifications d’intégration.


## 8. Analytics avec Kafka Streams

La projection Order écrit l’événement de création dans une outbox au sein de sa transaction MySQL. Un publieur transmet ensuite la ligne vers orders.created.v1 et réessaie en cas d’échec. La livraison de l’outbox est au moins une fois ; eventId permet d’éliminer les répétitions dans le traitement analytique.

```java
@Component @Transactional @RequiredArgsConstructor @ProcessingGroup("order-projection")
public class OrderProjection {
    @EventHandler
    public void on(OrderCreated event, EventMessage<?> message) throws JsonProcessingException {
        OrderView view = new OrderView();
        /* ... report des lignes, du statut et du total dans la vue de lecture ... */
        orders.save(view);
        if (!outbox.existsById(message.getIdentifier())) {   // MÊME transaction MySQL
            OrderOutbox row = new OrderOutbox();
            row.setEventId(message.getIdentifier());
            row.setCreatedAt(event.orderDate());
            row.setPayload(json.writeValueAsString(new OrderCreatedMessage(
                    message.getIdentifier(), event.id(), event.orderDate(), event.total())));
            outbox.save(row);                                // publie vers Kafka ensuite
        }
    }
}
```

*Listing 7 — Outbox transactionnelle : la vue et le message partagent la transaction.*

```java
public static KTable<Windowed<String>, Totals> build(StreamsBuilder builder, ObjectMapper json) {
    builder.addStateStore(Stores.keyValueStoreBuilder(
            Stores.persistentKeyValueStore(SEEN), Serdes.String(), Serdes.Long()));

    KStream<String, OrderCreatedMessage> input = builder
            .stream(TOPIC, Consumed.with(Serdes.String(), Serdes.String())
                    .withTimestampExtractor((record, partitionTime) ->   // temps d’événement
                            read(json, (String) record.value(), OrderCreatedMessage.class)
                                    .occurredAt().toEpochMilli()))
            .mapValues(value -> read(json, value, OrderCreatedMessage.class));

    return input.transform(Deduplicate::new, SEEN)           // dédoublonnage par eventId
            .groupByKey(Grouped.with(Serdes.String(), serde(json, OrderCreatedMessage.class)))
            .windowedBy(TimeWindows.ofSizeAndGrace(Duration.ofSeconds(5), Duration.ofDays(1)))
            .aggregate(() -> new Totals(0, new BigDecimal("0.00")),
                    (key, event, total) -> new Totals(total.count() + 1,     // nombre
                            total.total().add(event.total())),               // et montant
                    Materialized.<String, Totals, WindowStore<Bytes, byte[]>>as(WINDOWS)
                            .withKeySerde(Serdes.String())
                            .withValueSerde(serde(json, Totals.class))
                            .withRetention(Duration.ofDays(2)).withCachingDisabled());
}
```

*Listing 8 — Topologie Kafka Streams : fenêtres de 5 secondes, nombre et total.*

![Analyse en direct alimentée par le flux SSE : nombre et montant des créations par fenêtre de cinq secondes.](captures/14-analytics.jpg)

*Figure 16 — Analyse en direct alimentée par le flux SSE : nombre et montant des créations par fenêtre de cinq secondes.*

| Paramètre | Valeur ou comportement |
|---|---|
| Horloge | Temps d’événement occurredAt ; fenêtres non chevauchantes de 5 s |
| Agrégats | Nombre de créations et somme des montants BigDecimal |
| Traitement Kafka | exactly_once_v2 ; magasin de dédoublonnage durable |
| Retard et conservation | Grâce de 1 jour ; rétention des fenêtres de 2 jours |
| Affichage | REST et SSE authentifiés ; fenêtres récentes provisoires |

Une création supplémentaire de 449,00 MAD a produit dans l’interface une fenêtre contenant 1 commande et 449,00 MAD. Les créations restent comptées si les commandes sont ensuite abandonnées : cet indicateur mesure le flux de création, tandis que le montant du tableau de bord exclut les commandes abandonnées.


### 8.1. Garanties et interfaces analytiques

Cette section précise ce que la chaîne analytique garantit réellement, puis les interfaces offertes aux consultations. Elle distingue les garanties du transport Kafka de celles des échanges HTTP et Axon, afin qu’aucune propriété ne soit supposée au-delà de sa portée.


### De la projection au navigateur

Le découplage par outbox évite de perdre une publication entre l’écriture de la projection et l’envoi Kafka. Un arrêt après envoi mais avant marquage de la ligne peut toutefois provoquer une répétition ; la clé eventId et le magasin durable de dédoublonnage couvrent ce cas. exactly_once_v2 s’applique au traitement Kafka et ne transforme pas les échanges HTTP ou Axon en transaction globale.

Kafka Streams utilise un state store persistant, restaurable depuis Kafka. Les API de consultation lisent les fenêtres dans ce magasin. Le service n’annonce pas sa disponibilité si le moteur Streams est en erreur ; le navigateur peut distinguer une absence de résultat d’un moteur indisponible.

| Route | Données retournées |
|---|---|
| GET /api/analytics/windows?limit=60 | Fenêtres, bornes temporelles, nombre et montant ; intervalles vides inclus |
| GET /api/analytics/status | État du moteur de traitement |
| GET /api/analytics/stream | Flux text/event-stream authentifié, actualisé chaque seconde |


### Fenêtres provisoires et événements retardés

Une fenêtre est affectée d’après occurredAt, et non d’après l’heure de réception de la requête HTTP par le dashboard. La grâce d’un jour autorise les arrivées tardives dans cette limite. Les fenêtres récentes peuvent donc évoluer et sont signalées comme provisoires. Les tests vérifient les frontières de cinq secondes, les doublons et une livraison hors ordre dans la période de grâce.

La rétention de deux jours s’applique au magasin des fenêtres. Les identifiants déjà vus sont conservés sans purge dans le magasin de dédoublonnage de cette version ; sa croissance constitue une limite explicite du périmètre pédagogique.


## 9. Frontend React : accès à l’application

L’interface est développée avec React 18, Vite et TypeScript. La page d’accueil explique la fonction de l’application et oriente l’utilisateur vers Keycloak. Le nom du projet, le contexte Master SDIA et l’identité de l’auteur sont présents dans l’interface.

![Accueil public de SDIA Orders, avant authentification.](captures/01-accueil.jpg)

*Figure 17 — Accueil public de SDIA Orders, avant authentification.*


### Identité visuelle et navigation

Les variables CSS centralisent le bleu principal #1E5AA8, le bleu sombre #0B2A4A, l’orange #FF7A00 et le fond clair #F5F8FC. Les statuts utilisent des badges cohérents : création en bleu, activation en orange, expédition et livraison en vert, abandon en rouge.

La navigation donne accès aux clients, au catalogue, aux commandes et à l’analyse en direct selon les droits de l’utilisateur. Les formulaires gardent le focus clavier dans les modales. Les tableaux disposent d’un défilement propre sur les petits écrans ; le menu s’adapte au format mobile.

Une vérification responsive à 390 px a été réalisée pendant la validation initiale, avec navigation et absence de débordement horizontal de la page. Les captures de cette version du rapport documentent les écrans de bureau effectivement enregistrés.


### 9.1. Tableau de bord de gestion

![Vue d’ensemble ADMIN : commandes, montant, activité, stock et dernières commandes.](captures/15-dashboard.jpg)

*Figure 18 — Vue d’ensemble ADMIN : commandes, montant, activité, stock et dernières commandes.*

Le tableau de bord rassemble des indicateurs lisibles et des accès directs aux opérations courantes. Lors de la capture, il affiche 10 commandes, un montant de 8 242,20 MAD hors commandes abandonnées et 4 commandes livrées. Ces valeurs proviennent des données présentes dans l’environnement de démonstration, y compris les scénarios de vérification précédents.

| Zone | Usage |
|---|---|
| Indicateurs supérieurs | Nombre total, montant hors abandons, commandes en cours et livrées |
| Graphique | Nombre en bleu et montant en orange par fenêtre de cinq secondes |
| Stock | Produits disponibles, seuil faible ≤ 5 et ruptures |
| Dernières commandes | Client, date, montant, statut et accès au détail |

La liste des dernières commandes fait apparaître la commande livrée #751CC07E, la commande refusée #34BE6D75 et la création de 449,00 MAD utilisée pour observer une nouvelle fenêtre analytique.


### 9.2. Formulaires et retour utilisateur

La création de commande associe un client, une date, une adresse et une ou plusieurs lignes. L’utilisateur choisit les produits et les quantités, puis voit le calcul du montant. L’API recalcule les prix et les remises côté serveur afin que l’affichage ne constitue pas une source de confiance.

![Formulaire de création : Atlas Tech, un clavier K8 et total prévisionnel de 449,00 MAD.](captures/17-formulaire-commande.jpg)

*Figure 19 — Formulaire de création : Atlas Tech, un clavier K8 et total prévisionnel de 449,00 MAD.*

Les actions déclenchent des notifications de succès ou d’erreur. Pour une écriture CQRS, l’interface distingue l’acceptation de la commande et la mise à jour de la projection. Elle attend le résultat consultable avant de présenter un nouvel état comme acquis. Le détail d’une commande conserve le message d’un refus d’activation et permet une nouvelle tentative lorsque les conditions sont corrigées.

Les jetons sont conservés en mémoire dans le navigateur et renouvelés par le client OIDC. Une actualisation complète peut donc ramener vers l’authentification. Le frontend ne stocke pas un jeton durable dans localStorage.


## 10. Sécurité OAuth2 et OIDC

Keycloak 26.0.7 fournit le realm sdia, importé depuis keycloak/realm-export.json. Le client public sdia-frontend utilise le flux Authorization Code avec PKCE S256. Le navigateur est redirigé vers Keycloak pour la saisie des identifiants ; l’application ne recueille pas elle-même le mot de passe.

![Page de connexion Keycloak du realm SDIA, atteinte depuis l’application.](captures/02-keycloak-login.jpg)

*Figure 20 — Page de connexion Keycloak du realm SDIA, atteinte depuis l’application.*


### Validation des jetons

Après connexion, les appels API portent un Bearer JWT. Gateway et services vérifient la signature, l’expiration, l’issuer public http://localhost:8080/realms/sdia et l’audience sdia-api. Dans Compose, les services chargent les clés publiques à partir de l’adresse interne de Keycloak tout en conservant cet issuer public.

```java
@Bean
JwtDecoder jwtDecoder(@Value("${security.issuer}") String issuer,
                      @Value("${security.jwk-uri}") String jwks) {
    NimbusJwtDecoder decoder = NimbusJwtDecoder.withJwkSetUri(jwks).build();
    decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
            JwtValidators.createDefaultWithIssuer(issuer),       // signature, exp, issuer
            jwt -> jwt.getAudience() != null && jwt.getAudience().contains("sdia-api")
                    ? OAuth2TokenValidatorResult.success()       // audience obligatoire
                    : OAuth2TokenValidatorResult.failure(new OAuth2Error(
                            "invalid_token", "Missing sdia-api audience", null))));
    return decoder;
}

@Bean
JwtAuthenticationConverter jwtAuthenticationConverter() {
    JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
    converter.setJwtGrantedAuthoritiesConverter(jwt -> {
        Map<String, Object> realm = jwt.getClaim("realm_access");
        if (realm == null || !(realm.get("roles") instanceof Collection<?> roles))
            return List.of();
        return roles.stream()                                    // realm_access -> ROLE_*
                .map(role -> new SimpleGrantedAuthority("ROLE_" + role)).toList();
    });
    return converter;
}
```

*Listing 9 — Validation du jeton et conversion des rôles du realm en autorités Spring.*

Les règles de rôle interviennent ensuite, puis les contrôles d’appartenance sur les profils et les commandes. Un JWT valide ne donne donc pas accès aux données d’un autre client. Les six tests unitaires de sécurité couvrent un jeton correct, une audience absente ou incorrecte, un issuer incorrect, l’expiration et une signature invalide.


### 10.1. Rôles et isolation des ressources

![Console Keycloak : rôles ADMIN et CLIENT définis dans le realm sdia.](captures/06-keycloak-roles.jpg)

*Figure 21 — Console Keycloak : rôles ADMIN et CLIENT définis dans le realm sdia.*

| Fonction | ADMIN | CLIENT |
|---|---|---|
| Catalogue : consultation | Oui | Oui |
| Catalogue : création, stock, état | Oui | Non |
| Gestion des clients | Tous | Son profil |
| Création / lecture des commandes | Toutes | Ses commandes |
| Activation / abandon autorisé | Oui | Ses commandes |
| Préparation / expédition / livraison | Oui | Non |
| Analytics | Oui | Non |

Deux comptes de démonstration sont prévus : admin / admin, avec ADMIN et CLIENT ; client / client, avec CLIENT. Le client sdia-dev-cli sert uniquement aux tests locaux. Le realm importé et les comptes simplifient la reproduction de l’examen ; leurs mots de passe sont des valeurs de développement.

Les tests d’intégration ont vérifié les refus d’accès anonymes, les rôles, la confidentialité entre clients et les réponses 401 pour les jetons sans audience ou à signature altérée. Le flux SSE est soumis à l’authentification comme les autres interfaces analytiques.


## 11. Docker Compose et reproductibilité

Le déploiement regroupe douze conteneurs sur un réseau commun. Les sept applications Java et le frontend possèdent des Dockerfile multi-stage. Les images de base sont épinglées par digest ; les healthchecks, les dépendances conditionnées et les limites mémoire organisent leur démarrage.

```yaml
x-java-env: &java-env                       # configuration partagée par les 7 services Java
  CONFIG_SERVER_URL: http://config-service:9999
  EUREKA_URL: http://discovery-service:8761/eureka/
  AXON_SERVERS: axonserver:8124
  KAFKA_SERVERS: kafka:29092
  JWT_ISSUER: http://localhost:8080/realms/sdia
  JWT_JWK_URI: http://keycloak:8080/realms/sdia/protocol/openid-connect/certs
services:
  mysql:
    image: mysql:8.4.3
    mem_limit: 640m
    ports: ["127.0.0.1:3306:3306"]          # publication limitée à la machine locale
    volumes:
      - mysql-data:/var/lib/mysql
      - ./infra/mysql/init.sql:/docker-entrypoint-initdb.d/01-init.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h localhost -p$$MYSQL_ROOT_PASSWORD --silent"]
      interval: 10s
      timeout: 5s
      retries: 30
      start_period: 30s
  order-service:
    build: {context: ., dockerfile: order-service/Dockerfile}
    environment:
      <<: *java-env
      DB_URL: jdbc:mysql://mysql:3306/order_db?serverTimezone=UTC
    depends_on:                             # démarrage ordonné par l’état de santé réel
      <<: *business-dependencies            # config, eureka, mysql, axonserver, keycloak
      customer-service:  {condition: service_healthy}
      inventory-service: {condition: service_healthy}
      kafka:             {condition: service_healthy}
    ports: ["127.0.0.1:8083:8083"]
```

*Listing 10 — Extrait de docker-compose.yml : ancres, santé et dépendances ordonnées.*

```dockerfile
FROM maven:3.9.11-eclipse-temurin-17@sha256:e4a7ace3dc0d645ed97f8d9ad... AS build
WORKDIR /workspace
COPY . .
RUN --mount=type=cache,target=/root/.m2,sharing=locked mvn -q -DskipTests package

FROM eclipse-temurin:17-jre@sha256:4faa9eaf440514dd4f7ef71fecb92526e13...
WORKDIR /app
COPY --from=build /workspace/order-service/target/order-service-1.0.0-SNAPSHOT.jar app.jar
RUN groupadd --system sdia && useradd --system --gid sdia --home-dir /app sdia \
    && chown -R sdia:sdia /app
USER sdia                                   # exécution sans privilège root
EXPOSE 8083
HEALTHCHECK --interval=20s --timeout=5s --start-period=120s --retries=30 \
    CMD ... GET /actuator/health/readiness ... attend une réponse 200
ENTRYPOINT ["java","-jar","app.jar"]
```

*Listing 11 — Dockerfile multi-stage d’Order-Service : digest figé, utilisateur non root, healthcheck.*

Chaque service Java suit ce même modèle : compilation du réacteur Maven dans une première étape, puis image d’exécution JRE contenant le seul JAR. Les digests figés rendent la reconstruction déterministe et le healthcheck conditionne le démarrage des services qui en dépendent.

| Service | Port hôte principal | État relevé |
|---|---|---|
| frontend | 5173 | healthy |
| gateway-service | 8888 | healthy |
| customer-service | 8081 | healthy |
| inventory-service | 8082 | healthy |
| order-service | 8083 | healthy |
| analytics-service | 8084 | healthy |
| config-service | 9999 | healthy |
| discovery-service | 8761 | healthy |
| keycloak | 8080 | healthy |
| axonserver | 8024 / 8124 | healthy |
| kafka | 9092 | healthy |
| mysql | 3306 | healthy |

Le relevé docs/container-health.json du 30 novembre 2026 contient les douze états running / healthy. Les ports publiés sont liés à 127.0.0.1. Les données restent dans les volumes nommés lors d’un arrêt par docker compose down ; Keycloak persiste dans sa base MySQL séparée.


### Versions utilisées

| Couche | Versions du projet |
|---|---|
| Backend | Java 17 ; Spring Boot 3.2.12 ; Spring Cloud 2023.0.3 |
| Événements | Axon Framework 4.9.4 ; Axon Server 2024.1.4 ; Kafka 3.9.1 |
| Données et identité | MySQL 8.4.3 ; Keycloak 26.0.7 |
| Interface | React 18 ; Vite 5 ; TypeScript |


### 11.1. Validation exécutée

La validation combine les tests unitaires, la compilation de production du frontend, le déploiement réel et les scénarios d’intégration. Les résultats indiqués ci-dessous proviennent des commandes exécutées sur l’environnement local, et non d’une estimation à partir du code.

| Suite Maven | Tests | Échecs / erreurs |
|---|---|---|
| CustomerAggregate | 3 | 0 / 0 |
| ProductAggregate | 6 | 0 / 0 |
| OrderAggregate | 7 | 0 / 0 |
| OrderStockSaga | 3 | 0 / 0 |
| ApiSecurity | 6 | 0 / 0 |
| OrderTopology | 2 | 0 / 0 |
| TOTAL | 27 | 0 / 0 |

| Vérification | Résultat observé |
|---|---|
| mvn -q verify | Réussi ; 27 tests |
| npm ci puis npm run build | TypeScript et build Vite de production réussis |
| docker compose config --quiet | Configuration valide |
| Déploiement complet | 12 conteneurs healthy |
| python scripts/smoke.py --stage all | Code retour 0 ; ALL INTEGRATION CHECKS PASSED |
| Parcours navigateur | Création, activation, préparation, expédition, livraison et SSE observés |

```text
$ docker compose ps --format "table {{.Name}}\t{{.Image}}\t{{.Status}}"

NAME                            IMAGE                              STATUS
sdia-exam-analytics-service-1   sdia-exam-analytics-service        Up 2 hours (healthy)
sdia-exam-axonserver-1          axoniq/axonserver:2024.1.4         Up 2 hours (healthy)
sdia-exam-config-service-1      sdia-exam-config-service           Up 2 hours (healthy)
sdia-exam-customer-service-1    sdia-exam-customer-service         Up 2 hours (healthy)
sdia-exam-discovery-service-1   sdia-exam-discovery-service        Up 2 hours (healthy)
sdia-exam-frontend-1            sdia-exam-frontend                 Up 2 hours (healthy)
sdia-exam-gateway-service-1     sdia-exam-gateway-service          Up 2 hours (healthy)
sdia-exam-inventory-service-1   sdia-exam-inventory-service        Up 2 hours (healthy)
sdia-exam-kafka-1               apache/kafka:3.9.1                 Up 2 hours (healthy)
sdia-exam-keycloak-1            quay.io/keycloak/keycloak:26.0.7   Up 2 hours (healthy)
sdia-exam-mysql-1               mysql:8.4.3                        Up 2 hours (healthy)
sdia-exam-order-service-1       sdia-exam-order-service            Up 2 hours (healthy)
```

*Listing 12 — Sortie réelle de docker compose ps : les douze conteneurs sont healthy.*

Ce relevé provient de la pile effectivement en service le 30 novembre 2026, après deux heures de fonctionnement continu et après les scénarios illustrés dans ce rapport. Il confirme que les dépendances conditionnées et les healthchecks décrits à la section 11 se vérifient à l’exécution.

Le smoke test couvre les sept spécifications OpenAPI, les clients, le catalogue, les prix, les transitions, la compensation, une nouvelle tentative après réapprovisionnement, l’abandon, les rôles, les fenêtres Kafka et le SSE. Les preuves sont docs/unit-test-results.json, docs/integration-results.txt et docs/verification.md.

Un workflow GitHub Actions est fourni. Aucune réussite de CI distante n’est affirmée sans exécution observée. Le build frontend réussit avec un avertissement de taille de bundle ; son optimisation reste une amélioration possible.


## Bilan et limites


### Résultats obtenus

La réalisation couvre le périmètre fonctionnel demandé : clients, catégories, produits, commandes et analyse en direct. Le parcours illustré relie une commande de 1 007,20 MAD à ses réservations de stock puis à sa livraison. Le scénario de 6 146,00 MAD démontre le refus de stock insuffisant et le retour à un état cohérent après compensation.

La séparation CQRS est concrète : les commandes produisent les événements, les agrégats se reconstruisent à partir du journal, et les lectures utilisent leurs propres vues MySQL. La saga traite les réponses tardives et les reprises ; l’outbox et le dédoublonnage sécurisent le transfert vers les analytics dans les limites de leurs garanties respectives.


### Limites du déploiement pédagogique

- Les projections sont asynchrones : une écriture acceptée peut précéder la disponibilité de sa vue. Le frontend doit gérer cette cohérence éventuelle.
- Compose utilise des instances uniques. La présence de volumes et de healthchecks ne constitue pas une architecture à haute disponibilité ni une stratégie complète de sauvegarde.
- Axon et Kafka restent configurés pour l’usage local, sans sécurité interne de production. Le durcissement doit couvrir TLS, authentification interservices, secrets et exposition réseau.
- La validation des références client et produit à la création repose sur des appels synchrones. Une indisponibilité de ces services peut empêcher une nouvelle commande.
- Le magasin des identifiants analytiques ne purge pas ses clés. Une politique de rétention maîtrisée est nécessaire avant un usage de longue durée.
- Les analytics mesurent des créations de commandes. Ils ne constituent pas un chiffre d’affaires encaissé et ne retranchent pas les abandons ultérieurs.

### Perspectives

Les prolongements cohérents seraient la réplication des composants critiques, la sauvegarde et la restauration testées, une observabilité distribuée, la gestion externe des secrets et l’optimisation du frontend. Ces évolutions prolongent la démonstration sans modifier le rôle des agrégats, des projections et de la saga.


### Conclusion

Le projet montre comment associer Event Sourcing, CQRS et une coordination par saga à une application utilisable. Les captures et les tests relient les choix d’architecture à des comportements vérifiables : montants calculés côté serveur, transitions contrôlées, stock compensé, accès isolés et fenêtres analytiques actualisées.


## Annexe A — Lancement et exploitation locale

Prérequis : Docker Desktop avec Compose ; pour les tests hors Docker, Java 17, Maven 3.9+, Node 22+ et Python 3. Le premier build télécharge les images et dépendances. Le README recommande environ 8 Go de mémoire Docker et 20 Go de disque disponible pour les builds et caches.

```sh
git clone https://github.com/mustapha005/-Examen-blan.git
cd ./-Examen-blan
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 900
docker compose ps
# Interface : http://localhost:5173
# Comptes locaux : admin/admin ; client/client
# Gateway : http://localhost:8888
python scripts/smoke.py --stage all
docker compose logs --tail 50 order-service analytics-service
```

| Interface | Adresse locale |
|---|---|
| Application | http://localhost:5173 |
| Keycloak / realm | http://localhost:8080 / sdia |
| Axon Server | http://localhost:8024 |
| Eureka | http://localhost:8761 |
| Swagger Order | http://localhost:8083/swagger-ui.html |
| Configuration Customer | http://localhost:9999/customer-service/default |
| Santé gateway | http://localhost:8888/actuator/health |

Arrêt conservant les données : docker compose down. Ne pas exécuter simultanément les JVM locales et les services Compose sur les mêmes ports. Sous Windows, arrêter les seules JVM du projet avant de remplacer leurs JAR par Maven afin d’éviter les verrous de fichiers.

Le realm est importé lors de la première initialisation. Modifier le fichier JSON ne remplace pas automatiquement un realm déjà présent. Les identifiants fournis sont ceux de l’environnement de développement.


## Annexe B — API et fichiers utiles

| Domaine | Routes principales via la gateway :8888 |
|---|---|
| Clients | GET / POST /api/customers<br/>GET / PUT /api/customers/{id}<br/>GET / POST /api/customers/me |
| Catégories | GET / POST /api/categories<br/>GET /api/categories/{id} |
| Produits | GET / POST /api/products<br/>GET /api/products/{id}<br/>POST /api/products/{id}/restock<br/>PUT /api/products/{id}/state |
| Commandes | GET / POST /api/orders<br/>GET /api/orders/{id}<br/>POST /api/orders/{id}/activate<br/>POST /api/orders/{id}/abandon<br/>PUT /api/orders/{id}/status |
| Analytics | GET /api/analytics/windows<br/>GET /api/analytics/status<br/>GET /api/analytics/stream |

Les paramètres et schémas exacts sont exposés dans OpenAPI ; requests.http fournit des requêtes exécutables. Les écritures métier renvoient 202 Accepted avec l’identifiant et l’emplacement de la ressource. Les erreurs de validation, d’accès et de transition sont traitées côté serveur.

| Emplacement | Contenu |
|---|---|
| common/ | Contrats, règles métier, validation JWT et erreurs |
| Services métier | Packages command et query ; agrégats, projections et tests |
| order-service/ | Saga de stock et outbox transactionnelle |
| analytics-service/ | Topologie Kafka Streams, magasins, REST et SSE |
| docs/ | Schémas, rapport, captures et relevés de validation |
| scripts/ | Smoke test d’intégration et collecte des résultats JUnit |


## Annexe C — Sources et traçabilité

Le dépôt et les relevés d’exécution constituent les sources primaires de ce rapport. Les versions citées correspondent à celles épinglées dans le projet ; les références ci-dessous permettent de retrouver les concepts et les documentations de cette génération de la pile.

[Dépôt du projet — Mustapha Aarab / Examen-blan](https://github.com/mustapha005/-Examen-blan)

[Spring Boot 3.2 — prise en main et prérequis Java](https://docs.spring.io/spring-boot/docs/3.2.x/reference/html/getting-started.html)

[Spring Cloud — projet et compatibilité des versions](https://spring.io/projects/spring-cloud/)

[Axon Framework — intégration Spring Boot](https://docs.axoniq.io/axon-framework-reference/development/spring-boot-integration/)

[Axon Server — déploiement Docker](https://docs.axoniq.io/axon-server-installation/developer/docker/)

[Apache Kafka 3.9 — démarrage KRaft](https://kafka.apache.org/39/getting-started/quickstart/)

[Keycloak 26.0 — documentation serveur](https://www.keycloak.org/docs/26.0.0/server_admin/)


### Preuves présentes dans le dépôt

docs/unit-test-results.json détaille les six suites et les 27 cas exécutés. docs/integration-results.txt conserve la sortie du test complet. docs/container-health.json contient le relevé des douze conteneurs. docs/report-scenario.json conserve l’état final des commandes et produits utilisés pour les captures. Aucun jeton d’accès n’est inclus dans ces fichiers.

Les seize captures réelles figurent dans docs/captures. Les cinq schémas explicatifs figurent dans docs/figures. Les listings numérotés sont des extraits des fichiers cités dans le tableau de correspondance ; ils sont raccourcis par des coupures signalées, sans réécriture du code livré. Les versions Word, PDF et Markdown partagent le contenu source de docs/build-report.py. Les noms abrégés #751CC07E et #34BE6D75 correspondent aux identifiants complets conservés dans le relevé du scénario.


### Reproduction du rapport

Le script Python génère les schémas, le Markdown et le document Word à partir des captures enregistrées. Le PDF est exporté depuis Word afin de mettre à jour le sommaire, les champs et la pagination, puis toutes les pages sont rendues en images pour contrôler les figures, les tableaux et les sauts de page.

Auteur : Mustapha Aarab — Master SDIA, ENSET Mohammedia / Casablanca, UH2C. Rapport arrêté au 30 novembre 2026.
