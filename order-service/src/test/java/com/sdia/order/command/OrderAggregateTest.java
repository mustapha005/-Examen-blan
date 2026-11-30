package com.sdia.order.command;
import static com.sdia.common.Contracts.*;
import java.math.BigDecimal;
import java.time.*;
import java.util.List;
import org.axonframework.test.aggregate.AggregateTestFixture;
import org.junit.jupiter.api.Test;
class OrderAggregateTest {
    private final AggregateTestFixture<OrderAggregate> fixture = new AggregateTestFixture<>(OrderAggregate.class);
    private List<Line> lines() { return List.of(new Line("l1","p1","Clavier",2,new BigDecimal("100.00"),new BigDecimal("0.10"),new BigDecimal("180.00"))); }
    private OrderCreated created() { return new OrderCreated("o1","c1",Instant.parse("2026-11-30T12:00:00Z"),LocalDate.of(2026,12,3),"Casa",lines(),new BigDecimal("180.00")); }
    @Test void activationWaitsForStockConfirmation() {
        fixture.given(created()).when(new RequestOrderActivation("o1","a1"))
                .expectEvents(new OrderActivationRequested("o1","a1",lines()));
    }
    @Test void pendingActivationCannotBeAbandoned() {
        fixture.given(created(),new OrderActivationRequested("o1","a1",lines()))
                .when(new ChangeOrderStatus("o1",OrderStatus.ABANDONED))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }
    @Test void cannotSkipPreparation() {
        fixture.given(created(),new OrderActivationRequested("o1","a1",lines()),new OrderActivated("o1","a1"))
                .when(new ChangeOrderStatus("o1",OrderStatus.SHIPPED))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }
    @Test void failedActivationCanBeRetriedWithNewId() {
        fixture.given(created(),new OrderActivationRequested("o1","a1",lines()),new OrderActivationFailed("o1","a1","No stock"))
                .when(new RequestOrderActivation("o1","a2")).expectEvents(new OrderActivationRequested("o1","a2",lines()));
    }
    @Test void ignoresStaleConfirmation() {
        fixture.given(created(),new OrderActivationRequested("o1","a2",lines()))
                .when(new ConfirmOrderActivation("o1","a1")).expectException(IllegalArgumentException.class).expectNoEvents();
    }
    @Test void abandonmentCarriesReservationForCompensation() {
        fixture.given(created(),new OrderActivationRequested("o1","a1",lines()),new OrderActivated("o1","a1"))
                .when(new ChangeOrderStatus("o1",OrderStatus.ABANDONED))
                .expectEvents(new OrderAbandoned("o1","a1",lines()));
    }
    @Test void rejectsForgedPriceTotal() {
        fixture.givenNoPriorActivity().when(new CreateOrder("o1","c1",Instant.now(),LocalDate.of(2027,1,1),"Casa",lines(),BigDecimal.ONE))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }
}

