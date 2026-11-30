package com.sdia.order.command;
import static com.sdia.common.Contracts.*;
import com.fasterxml.jackson.annotation.JsonAutoDetect;
import com.fasterxml.jackson.annotation.JsonIgnore;
import java.util.LinkedHashSet;
import java.util.Set;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.modelling.saga.*;
import org.axonframework.spring.stereotype.Saga;
import org.springframework.beans.factory.annotation.Autowired;

@Saga @ProcessingGroup("order-stock-saga")
@JsonAutoDetect(fieldVisibility = JsonAutoDetect.Visibility.ANY, getterVisibility = JsonAutoDetect.Visibility.NONE,
        isGetterVisibility = JsonAutoDetect.Visibility.NONE)
public class OrderStockSaga {
    private String orderId;
    private String activationId;
    private Set<String> pending = new LinkedHashSet<>();
    private Set<String> reserved = new LinkedHashSet<>();
    private String failure;
    @Autowired @JsonIgnore private transient CommandGateway commands;

    @StartSaga @SagaEventHandler(associationProperty = "id")
    public void on(OrderActivationRequested event) {
        orderId = event.id(); activationId = event.activationId();
        SagaLifecycle.associateWith("activationId", activationId);
        event.lines().forEach(line -> pending.add(line.productId()));
        for (Line line : event.lines()) {
            commands.sendAndWait(new ReserveProduct(line.productId(), activationId, orderId, line.quantity()));
        }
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
        if (!pending.isEmpty()) return;
        if (failure == null) commands.sendAndWait(new ConfirmOrderActivation(orderId, activationId));
        else {
            for (String productId : reserved) commands.sendAndWait(new ReleaseProduct(productId, activationId, orderId));
            commands.sendAndWait(new RejectOrderActivation(orderId, activationId, failure));
        }
        SagaLifecycle.end();
    }
    @StartSaga @SagaEventHandler(associationProperty = "id")
    public void on(OrderAbandoned event) {
        if (event.activationId() != null) {
            for (Line line : event.lines()) {
                commands.sendAndWait(new ReleaseProduct(line.productId(), event.activationId(), event.id()));
            }
        }
        SagaLifecycle.end();
    }
}

