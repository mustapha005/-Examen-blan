# Diagramme de classes global

**Mustapha Aarab — Master SDIA — Examen Systèmes Distribués**

```mermaid
classDiagram
    direction LR
    class CustomerAggregate {
      String id
      String name
      String address
      String email
      String phone
      handle(CreateCustomer)
      handle(UpdateCustomer)
      on(CustomerCreated)
      on(CustomerUpdated)
    }
    class CustomerView {
      String id
      String name
      String address
      String email
      String phone
      String ownerSubject
    }
    class CategoryAggregate {
      String id
      handle(CreateCategory)
      on(CategoryCreated)
    }
    class CategoryView {
      String id
      String name
      String description
    }
    class ProductAggregate {
      String id
      String categoryId
      BigDecimal price
      int stockQuantity
      ProductState state
      Map reservations
      handle(CreateProduct)
      handle(ReserveProduct)
      handle(ReleaseProduct)
      handle(RestockProduct)
      handle(ChangeProductState)
    }
    class ProductView {
      String id
      String name
      BigDecimal price
      int stockQuantity
      ProductState state
      String categoryId
    }
    class OrderAggregate {
      String id
      String customerId
      OrderStatus status
      String activeActivationId
      boolean activationPending
      BigDecimal total
      List lines
      handle(CreateOrder)
      handle(RequestOrderActivation)
      handle(ConfirmOrderActivation)
      handle(RejectOrderActivation)
      handle(ChangeOrderStatus)
    }
    class OrderView {
      String id
      String customerId
      Instant orderDate
      LocalDate deliveryDate
      String deliveryAddress
      OrderStatus status
      boolean activationPending
      String activationFailure
      BigDecimal total
      List lines
    }
    class OrderLine {
      String id
      String productId
      String productName
      int quantity
      BigDecimal unitPrice
      BigDecimal discount
      BigDecimal lineTotal
    }
    class OrderStockSaga {
      String orderId
      String activationId
      Set pending
      Set reserved
      String failure
      on(OrderActivationRequested)
      on(StockReserved)
      on(StockReservationRejected)
      on(OrderAbandoned)
    }
    class OrderOutbox {
      String eventId
      String payload
      boolean published
      Instant createdAt
    }
    class OrderCreatedMessage {
      String eventId
      String orderId
      Instant occurredAt
      BigDecimal total
    }
    class WindowResult {
      long start
      long end
      long count
      BigDecimal total
    }
    class ProductState {
      <<enumeration>>
      AVAILABLE
      OUT_OF_STOCK
      IN_PRODUCTION
      DISCONTINUED
    }
    class OrderStatus {
      <<enumeration>>
      CREATED
      ACTIVATED
      ABANDONED
      IN_PREPARATION
      SHIPPED
      DELIVERED
    }
    CategoryView "1" <-- "*" ProductView : appartient
    CustomerView "1" <-- "*" OrderView : concerne
    OrderView "1" *-- "*" OrderLine : lignes
    ProductView "1" <-- "*" OrderLine : référence
    CustomerAggregate ..> CustomerView : événements / projection
    CategoryAggregate ..> CategoryView : CategoryCreated
    ProductAggregate ..> ProductView : événements / projection
    OrderAggregate ..> OrderView : événements / projection
    ProductAggregate --> ProductState
    OrderAggregate --> OrderStatus
    OrderStockSaga ..> ProductAggregate : réserver / compenser
    OrderStockSaga ..> OrderAggregate : confirmer / refuser
    OrderView ..> OrderOutbox : transaction de projection
    OrderOutbox ..> OrderCreatedMessage : publication Kafka
    OrderCreatedMessage ..> WindowResult : Kafka Streams 5 secondes
```

## Contrats et séparation

Les commandes et événements immuables sont regroupés dans `common/.../Contracts.java`. Une commande cible un identifiant d'agrégat. Une création produit un événement de création, une mise à jour un événement de mise à jour. Les opérations de stock produisent `StockReserved`, `StockReservationRejected`, `StockReleased`, `ProductRestocked` ou `ProductStateChanged`.

La commande `RequestOrderActivation` produit `OrderActivationRequested`. La saga collecte un résultat par produit, puis envoie `ConfirmOrderActivation` ou compense les réservations et envoie `RejectOrderActivation`. Le passage au statut ACTIVATED est donc lié au succès du stock.

Aucune association JPA ne traverse un service. `customerId`, `categoryId` et `productId` sont des références explicites. Les agrégats ne sont pas des entités JPA : MySQL ne contient que les projections, les jetons de suivi Axon, les sagas et l'outbox.

## Commandes et événements

```mermaid
classDiagram
  direction LR
  class CreateCustomer {
    <<command>>
  }
  class UpdateCustomer {
    <<command>>
  }
  class CustomerCreated {
    <<event>>
  }
  class CustomerUpdated {
    <<event>>
  }
  class CreateCategory {
    <<command>>
  }
  class CategoryCreated {
    <<event>>
  }
  class CreateProduct {
    <<command>>
  }
  class RestockProduct {
    <<command>>
  }
  class ChangeProductState {
    <<command>>
  }
  class ReserveProduct {
    <<command>>
  }
  class ReleaseProduct {
    <<command>>
  }
  class ProductCreated {
    <<event>>
  }
  class ProductRestocked {
    <<event>>
  }
  class ProductStateChanged {
    <<event>>
  }
  class StockReserved {
    <<event>>
  }
  class StockReservationRejected {
    <<event>>
  }
  class StockReleased {
    <<event>>
  }
  class CreateOrder {
    <<command>>
  }
  class RequestOrderActivation {
    <<command>>
  }
  class ConfirmOrderActivation {
    <<command>>
  }
  class RejectOrderActivation {
    <<command>>
  }
  class ChangeOrderStatus {
    <<command>>
  }
  class OrderCreated {
    <<event>>
  }
  class OrderActivationRequested {
    <<event>>
  }
  class OrderActivated {
    <<event>>
  }
  class OrderActivationFailed {
    <<event>>
  }
  class OrderStatusChanged {
    <<event>>
  }
  class OrderAbandoned {
    <<event>>
  }
  CreateCustomer --> CustomerAggregate : traite
  UpdateCustomer --> CustomerAggregate : traite
  CustomerAggregate --> CustomerCreated : émet
  CustomerAggregate --> CustomerUpdated : émet
  CustomerCreated --> CustomerView : projette
  CustomerUpdated --> CustomerView : projette
  CreateCategory --> CategoryAggregate
  CategoryAggregate --> CategoryCreated
  CategoryCreated --> CategoryView
  CreateProduct --> ProductAggregate
  RestockProduct --> ProductAggregate
  ChangeProductState --> ProductAggregate
  ReserveProduct --> ProductAggregate
  ReleaseProduct --> ProductAggregate
  ProductAggregate --> ProductCreated
  ProductAggregate --> ProductRestocked
  ProductAggregate --> ProductStateChanged
  ProductAggregate --> StockReserved
  ProductAggregate --> StockReservationRejected
  ProductAggregate --> StockReleased
  ProductCreated --> ProductView
  StockReserved --> ProductView
  StockReleased --> ProductView
  CreateOrder --> OrderAggregate
  RequestOrderActivation --> OrderAggregate
  ConfirmOrderActivation --> OrderAggregate
  RejectOrderActivation --> OrderAggregate
  ChangeOrderStatus --> OrderAggregate
  OrderAggregate --> OrderCreated
  OrderAggregate --> OrderActivationRequested
  OrderAggregate --> OrderActivated
  OrderAggregate --> OrderActivationFailed
  OrderAggregate --> OrderStatusChanged
  OrderAggregate --> OrderAbandoned
  OrderActivationRequested --> OrderStockSaga
  StockReserved --> OrderStockSaga
  StockReservationRejected --> OrderStockSaga
  OrderAbandoned --> OrderStockSaga
  OrderStockSaga --> ReserveProduct
  OrderStockSaga --> ReleaseProduct
  OrderStockSaga --> ConfirmOrderActivation
  OrderStockSaga --> RejectOrderActivation
  OrderCreated --> OrderView
  OrderActivated --> OrderView
  OrderStatusChanged --> OrderView
```
