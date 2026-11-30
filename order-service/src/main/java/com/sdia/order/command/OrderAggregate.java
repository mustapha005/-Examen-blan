package com.sdia.order.command;
import static com.sdia.common.Contracts.*;
import static org.axonframework.modelling.command.AggregateLifecycle.apply;
import com.sdia.common.Rules;
import java.math.BigDecimal;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.eventsourcing.EventSourcingHandler;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.spring.stereotype.Aggregate;

@Aggregate
public class OrderAggregate {
    @AggregateIdentifier private String id;
    private String customerId;
    private List<Line> lines;
    private OrderStatus status;
    private boolean activationPending;
    private String activeActivationId;

    protected OrderAggregate() {}
    @CommandHandler public OrderAggregate(CreateOrder cmd) {
        Rules.text(cmd.id(), "Id"); Rules.text(cmd.customerId(), "Customer"); Rules.text(cmd.deliveryAddress(), "Delivery address");
        Rules.require(cmd.orderDate() != null && cmd.deliveryDate() != null, "Order and delivery dates are required");
        Rules.require(cmd.lines() != null && !cmd.lines().isEmpty() && cmd.lines().size() <= 100, "An order requires 1 to 100 lines");
        Set<String> productIds = new HashSet<>();
        BigDecimal computed = BigDecimal.ZERO;
        for (Line line : cmd.lines()) {
            Rules.text(line.id(), "Line id"); Rules.text(line.productId(), "Product id");
            Rules.require(productIds.add(line.productId()), "Use one line per product");
            BigDecimal expected = Rules.lineTotal(line.quantity(), line.unitPrice(), line.discount());
            Rules.require(expected.compareTo(line.lineTotal()) == 0, "Incorrect line total");
            computed = computed.add(expected);
        }
        Rules.require(computed.compareTo(cmd.total()) == 0, "Incorrect order total");
        apply(new OrderCreated(cmd.id(), cmd.customerId(), cmd.orderDate(), cmd.deliveryDate(),
                cmd.deliveryAddress(), List.copyOf(cmd.lines()), Rules.money(computed)));
    }
    @CommandHandler public void handle(RequestOrderActivation cmd) {
        Rules.require(status == OrderStatus.CREATED && !activationPending, "Only a CREATED order without pending activation can be activated");
        apply(new OrderActivationRequested(id, Rules.text(cmd.activationId(), "Activation id"), lines));
    }
    @CommandHandler public void handle(ConfirmOrderActivation cmd) {
        if (status == OrderStatus.ACTIVATED && cmd.activationId().equals(activeActivationId)) return;
        Rules.require(activationPending && cmd.activationId().equals(activeActivationId), "Stale activation result");
        apply(new OrderActivated(id, cmd.activationId()));
    }
    @CommandHandler public void handle(RejectOrderActivation cmd) {
        if (!activationPending) return;
        Rules.require(cmd.activationId().equals(activeActivationId), "Stale activation failure");
        apply(new OrderActivationFailed(id, cmd.activationId(), cmd.reason()));
    }
    @CommandHandler public void handle(ChangeOrderStatus cmd) {
        Rules.require(!activationPending, "Wait for stock reservation to finish");
        if (cmd.status() == OrderStatus.ABANDONED) {
            Rules.require(status == OrderStatus.CREATED || status == OrderStatus.ACTIVATED, "This order can no longer be abandoned");
            apply(new OrderAbandoned(id, activeActivationId, lines));
            return;
        }
        boolean valid = status == OrderStatus.ACTIVATED && cmd.status() == OrderStatus.IN_PREPARATION
                || status == OrderStatus.IN_PREPARATION && cmd.status() == OrderStatus.SHIPPED
                || status == OrderStatus.SHIPPED && cmd.status() == OrderStatus.DELIVERED;
        Rules.require(valid, "Invalid order status transition: " + status + " -> " + cmd.status());
        apply(new OrderStatusChanged(id, cmd.status()));
    }
    @EventSourcingHandler public void on(OrderCreated event) {
        id = event.id(); customerId = event.customerId(); lines = event.lines(); status = OrderStatus.CREATED;
    }
    @EventSourcingHandler public void on(OrderActivationRequested event) {
        activationPending = true; activeActivationId = event.activationId();
    }
    @EventSourcingHandler public void on(OrderActivated event) { activationPending = false; status = OrderStatus.ACTIVATED; }
    @EventSourcingHandler public void on(OrderActivationFailed event) { activationPending = false; activeActivationId = null; }
    @EventSourcingHandler public void on(OrderStatusChanged event) { status = event.status(); }
    @EventSourcingHandler public void on(OrderAbandoned event) { status = OrderStatus.ABANDONED; }
}

