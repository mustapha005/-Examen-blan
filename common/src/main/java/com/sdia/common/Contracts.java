package com.sdia.common;

import java.io.Serializable;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import org.axonframework.modelling.command.TargetAggregateIdentifier;

/** Versioned shared contracts; no JPA entities or aggregate state crosses services. */
public final class Contracts {
    private Contracts() {}
    public enum ProductState { AVAILABLE, OUT_OF_STOCK, IN_PRODUCTION, DISCONTINUED }
    public enum OrderStatus { CREATED, ACTIVATED, ABANDONED, IN_PREPARATION, SHIPPED, DELIVERED }

    public record CreateCustomer(@TargetAggregateIdentifier String id, String name, String address,
            String email, String phone, String ownerSubject) {}
    public record UpdateCustomer(@TargetAggregateIdentifier String id, String name, String address,
            String email, String phone) {}
    public record CustomerCreated(String id, String name, String address, String email, String phone, String ownerSubject) {}
    public record CustomerUpdated(String id, String name, String address, String email, String phone) {}
    public record CreateCategory(@TargetAggregateIdentifier String id, String name, String description) {}
    public record CategoryCreated(String id, String name, String description) {}
    public record CreateProduct(@TargetAggregateIdentifier String id, String name, BigDecimal price,
            int stockQuantity, ProductState state, String categoryId) {}
    public record ProductCreated(String id, String name, BigDecimal price, int stockQuantity,
            ProductState state, String categoryId) {}
    public record RestockProduct(@TargetAggregateIdentifier String id, int quantity) {}
    public record ProductRestocked(String id, int quantity) {}
    public record ChangeProductState(@TargetAggregateIdentifier String id, ProductState state) {}
    public record ProductStateChanged(String id, ProductState state) {}
    public record ReserveProduct(@TargetAggregateIdentifier String id, String activationId, String orderId, int quantity) {}
    public record ReleaseProduct(@TargetAggregateIdentifier String id, String activationId, String orderId) {}
    public record StockReserved(String productId, String activationId, String orderId, int quantity) {}
    public record StockReservationRejected(String productId, String activationId, String orderId, String reason) {}
    public record StockReleased(String productId, String activationId, String orderId, int quantity) {}

    public record Line(String id, String productId, String productName, int quantity,
            BigDecimal unitPrice, BigDecimal discount, BigDecimal lineTotal) implements Serializable {}
    public record CreateOrder(@TargetAggregateIdentifier String id, String customerId, Instant orderDate,
            LocalDate deliveryDate, String deliveryAddress, List<Line> lines, BigDecimal total) {}
    public record OrderCreated(String id, String customerId, Instant orderDate, LocalDate deliveryDate,
            String deliveryAddress, List<Line> lines, BigDecimal total) {}
    public record RequestOrderActivation(@TargetAggregateIdentifier String id, String activationId) {}
    public record OrderActivationRequested(String id, String activationId, List<Line> lines) {}
    public record ConfirmOrderActivation(@TargetAggregateIdentifier String id, String activationId) {}
    public record RejectOrderActivation(@TargetAggregateIdentifier String id, String activationId, String reason) {}
    public record OrderActivated(String id, String activationId) {}
    public record OrderActivationFailed(String id, String activationId, String reason) {}
    public record ChangeOrderStatus(@TargetAggregateIdentifier String id, OrderStatus status) {}
    public record OrderStatusChanged(String id, OrderStatus status) {}
    public record OrderAbandoned(String id, String activationId, List<Line> lines) {}

    public record CommandReceipt(String id, String message) {}
    public record OrderCreatedMessage(String eventId, String orderId, Instant occurredAt, BigDecimal total) {}
}

