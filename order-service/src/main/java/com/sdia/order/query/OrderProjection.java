package com.sdia.order.query;
import static com.sdia.common.Contracts.*;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.eventhandling.EventHandler;
import org.axonframework.eventhandling.EventMessage;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component @Transactional @RequiredArgsConstructor @ProcessingGroup("order-projection")
public class OrderProjection {
    private final OrderRepository orders;
    private final OutboxRepository outbox;
    private final ObjectMapper json;
    @EventHandler
    public void on(OrderCreated event, EventMessage<?> message) throws JsonProcessingException {
        OrderView view = new OrderView(); view.setId(event.id()); view.setCustomerId(event.customerId());
        view.setOrderDate(event.orderDate()); view.setDeliveryDate(event.deliveryDate()); view.setDeliveryAddress(event.deliveryAddress());
        view.setStatus(OrderStatus.CREATED); view.setTotal(event.total());
        for (Line line : event.lines()) {
            OrderLineView row = new OrderLineView(); row.setId(line.id()); row.setProductId(line.productId()); row.setProductName(line.productName());
            row.setQuantity(line.quantity()); row.setUnitPrice(line.unitPrice()); row.setDiscount(line.discount()); row.setLineTotal(line.lineTotal());
            view.getLines().add(row);
        }
        orders.save(view);
        if (!outbox.existsById(message.getIdentifier())) {
            OrderOutbox row = new OrderOutbox(); row.setEventId(message.getIdentifier()); row.setCreatedAt(event.orderDate());
            row.setPayload(json.writeValueAsString(new OrderCreatedMessage(message.getIdentifier(), event.id(), event.orderDate(), event.total())));
            outbox.save(row);
        }
    }
    @EventHandler public void on(OrderActivationRequested event) {
        OrderView view = get(event.id()); view.setActivationPending(true); view.setActivationFailure(null); orders.save(view);
    }
    @EventHandler public void on(OrderActivated event) {
        OrderView view = get(event.id()); view.setStatus(OrderStatus.ACTIVATED); view.setActivationPending(false); orders.save(view);
    }
    @EventHandler public void on(OrderActivationFailed event) {
        OrderView view = get(event.id()); view.setActivationPending(false); view.setActivationFailure(event.reason()); orders.save(view);
    }
    @EventHandler public void on(OrderStatusChanged event) {
        OrderView view = get(event.id()); view.setStatus(event.status()); orders.save(view);
    }
    @EventHandler public void on(OrderAbandoned event) {
        OrderView view = get(event.id()); view.setStatus(OrderStatus.ABANDONED); orders.save(view);
    }
    private OrderView get(String id) { return orders.findById(id).orElseThrow(); }
}

