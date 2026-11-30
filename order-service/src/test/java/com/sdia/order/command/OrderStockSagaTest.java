package com.sdia.order.command;
import static com.sdia.common.Contracts.*;
import java.math.BigDecimal;
import java.util.List;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.test.saga.SagaTestFixture;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
class OrderStockSagaTest {
    private SagaTestFixture<OrderStockSaga> fixture;
    private Line line(String product) { return new Line("l"+product,product,product,2,BigDecimal.TEN,BigDecimal.ZERO,new BigDecimal("20.00")); }
    @BeforeEach void setup() {
        fixture = new SagaTestFixture<>(OrderStockSaga.class);
        fixture.registerCommandGateway(CommandGateway.class);
    }
    @Test void confirmsAfterEveryProductHasReserved() {
        var request = new OrderActivationRequested("o1","a1",List.of(line("p1"),line("p2")));
        fixture.givenAPublished(request).andThenAPublished(new StockReserved("p1","a1","o1",2))
                .whenPublishingA(new StockReserved("p2","a1","o1",2))
                .expectDispatchedCommands(new ConfirmOrderActivation("o1","a1")).expectActiveSagas(0);
    }
    @Test void waitsForLateSuccessThenCompensatesAfterRejection() {
        var request = new OrderActivationRequested("o1","a1",List.of(line("p1"),line("p2")));
        fixture.givenAPublished(request).andThenAPublished(new StockReservationRejected("p2","a1","o1","No stock"))
                .whenPublishingA(new StockReserved("p1","a1","o1",2))
                .expectDispatchedCommands(new ReleaseProduct("p1","a1","o1"),new RejectOrderActivation("o1","a1","No stock"))
                .expectActiveSagas(0);
    }
    @Test void abandonRestoresStock() {
        fixture.givenNoPriorActivity().whenPublishingA(new OrderAbandoned("o1","a1",List.of(line("p1"))))
                .expectDispatchedCommands(new ReleaseProduct("p1","a1","o1")).expectActiveSagas(0);
    }
}

