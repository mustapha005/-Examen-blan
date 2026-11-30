package com.sdia.inventory.command;
import static com.sdia.common.Contracts.*;
import java.math.BigDecimal;
import org.axonframework.test.aggregate.AggregateTestFixture;
import org.junit.jupiter.api.Test;
class ProductAggregateTest {
    private final AggregateTestFixture<ProductAggregate> fixture = new AggregateTestFixture<>(ProductAggregate.class);
    private ProductCreated created() { return new ProductCreated("p1","Clavier",new BigDecimal("100.00"),5,ProductState.AVAILABLE,"cat1"); }
    @Test void rejectsInsufficientStockAsBusinessEvent() {
        fixture.given(created()).when(new ReserveProduct("p1","a1","o1",6)).expectSuccessfulHandlerExecution()
                .expectEvents(new StockReservationRejected("p1","a1","o1","Product unavailable or insufficient stock"));
    }
    @Test void reservesOnlyOnce() {
        fixture.given(created(),new StockReserved("p1","a1","o1",3))
                .when(new ReserveProduct("p1","a1","o1",3)).expectSuccessfulHandlerExecution().expectNoEvents();
    }
    @Test void compensatesExactlyTheReservedQuantity() {
        fixture.given(created(),new StockReserved("p1","a1","o1",3))
                .when(new ReleaseProduct("p1","a1","o1")).expectEvents(new StockReleased("p1","a1","o1",3));
    }
    @Test void releaseIsIdempotent() {
        fixture.given(created(),new StockReserved("p1","a1","o1",3),new StockReleased("p1","a1","o1",3))
                .when(new ReleaseProduct("p1","a1","o1")).expectSuccessfulHandlerExecution().expectNoEvents();
    }
    @Test void validatesStateAgainstStock() {
        fixture.given(created()).when(new ChangeProductState("p1",ProductState.OUT_OF_STOCK))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }
    @Test void preventsOversellingAcrossDifferentOrders() {
        fixture.given(created(),new StockReserved("p1","a1","o1",4))
                .when(new ReserveProduct("p1","a2","o2",2))
                .expectEvents(new StockReservationRejected("p1","a2","o2","Product unavailable or insufficient stock"));
    }
}

