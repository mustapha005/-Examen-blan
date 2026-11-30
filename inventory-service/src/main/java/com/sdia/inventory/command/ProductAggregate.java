package com.sdia.inventory.command;

import static com.sdia.common.Contracts.*;
import static org.axonframework.modelling.command.AggregateLifecycle.apply;
import com.sdia.common.Rules;
import java.math.BigDecimal;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.eventsourcing.EventSourcingHandler;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.spring.stereotype.Aggregate;

@Aggregate
public class ProductAggregate {
    @AggregateIdentifier private String id;
    private String categoryId;
    private BigDecimal price;
    private int stockQuantity;
    private ProductState state;
    private final Map<String, Integer> reservations = new HashMap<>();
    private final Set<String> released = new HashSet<>();
    protected ProductAggregate() {}

    @CommandHandler
    public ProductAggregate(CreateProduct cmd) {
        Rules.require(cmd.stockQuantity() >= 0 && cmd.stockQuantity() <= 1000000000, "Invalid stock quantity");
        Rules.require(cmd.state() != null, "State is required");
        checkState(cmd.state(), cmd.stockQuantity());
        apply(new ProductCreated(Rules.text(cmd.id(), "Id"), Rules.text(cmd.name(), "Name"),
                Rules.money(cmd.price()), cmd.stockQuantity(), cmd.state(), Rules.text(cmd.categoryId(), "Category")));
    }
    @CommandHandler
    public void handle(ReserveProduct cmd) {
        Rules.require(cmd.quantity() > 0, "Reservation quantity must be positive");
        if (reservations.containsKey(cmd.activationId())) return;
        if (released.contains(cmd.activationId()) || state != ProductState.AVAILABLE || stockQuantity < cmd.quantity()) {
            apply(new StockReservationRejected(id, cmd.activationId(), cmd.orderId(), "Product unavailable or insufficient stock"));
            return;
        }
        apply(new StockReserved(id, cmd.activationId(), cmd.orderId(), cmd.quantity()));
    }
    @CommandHandler
    public void handle(ReleaseProduct cmd) {
        Integer quantity = reservations.get(cmd.activationId());
        if (quantity != null) apply(new StockReleased(id, cmd.activationId(), cmd.orderId(), quantity));
    }
    @CommandHandler
    public void handle(RestockProduct cmd) {
        Rules.require(state != ProductState.DISCONTINUED, "Discontinued product cannot be restocked");
        Rules.require(cmd.quantity() > 0 && (long) stockQuantity + cmd.quantity() <= 1000000000, "Invalid restock quantity");
        apply(new ProductRestocked(id, cmd.quantity()));
    }
    @CommandHandler
    public void handle(ChangeProductState cmd) {
        Rules.require(cmd.state() != null, "State is required");
        checkState(cmd.state(), stockQuantity);
        apply(new ProductStateChanged(id, cmd.state()));
    }
    private static void checkState(ProductState state, int quantity) {
        Rules.require(state != ProductState.AVAILABLE || quantity > 0, "AVAILABLE requires positive stock");
        Rules.require(state != ProductState.OUT_OF_STOCK || quantity == 0, "OUT_OF_STOCK requires zero stock");
    }
    @EventSourcingHandler
    public void on(ProductCreated event) {
        id = event.id(); categoryId = event.categoryId(); price = event.price();
        stockQuantity = event.stockQuantity(); state = event.state();
    }
    @EventSourcingHandler
    public void on(StockReserved event) {
        reservations.put(event.activationId(), event.quantity()); stockQuantity -= event.quantity();
        if (stockQuantity == 0) state = ProductState.OUT_OF_STOCK;
    }
    @EventSourcingHandler
    public void on(StockReleased event) {
        reservations.remove(event.activationId()); released.add(event.activationId()); stockQuantity += event.quantity();
        if (state == ProductState.OUT_OF_STOCK && stockQuantity > 0) state = ProductState.AVAILABLE;
    }
    @EventSourcingHandler
    public void on(ProductRestocked event) {
        stockQuantity += event.quantity();
        if (state == ProductState.OUT_OF_STOCK) state = ProductState.AVAILABLE;
    }
    @EventSourcingHandler public void on(ProductStateChanged event) { state = event.state(); }
}

