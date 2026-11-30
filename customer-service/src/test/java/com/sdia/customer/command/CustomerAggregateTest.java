package com.sdia.customer.command;
import static com.sdia.common.Contracts.*;
import org.axonframework.test.aggregate.AggregateTestFixture;
import org.junit.jupiter.api.Test;
class CustomerAggregateTest {
    private final AggregateTestFixture<CustomerAggregate> fixture = new AggregateTestFixture<>(CustomerAggregate.class);
    @Test void createsThenReplaysBeforeUpdate() {
        fixture.given(new CustomerCreated("c1", "Mustapha", "Casablanca", "m@sdia.local", "0600000000", null))
                .when(new UpdateCustomer("c1", "Aarab", "Mohammedia", "a@sdia.local", "0611111111"))
                .expectSuccessfulHandlerExecution()
                .expectEvents(new CustomerUpdated("c1", "Aarab", "Mohammedia", "a@sdia.local", "0611111111"));
    }
    @Test void rejectsInvalidEmailAtCommandBoundary() {
        fixture.givenNoPriorActivity().when(new CreateCustomer("c1", "M", "Casa", "invalid", "0600", null))
                .expectException(IllegalArgumentException.class).expectNoEvents();
    }
    @Test void createsCustomer() {
        fixture.givenNoPriorActivity().when(new CreateCustomer("c1", "M", "Casa", "m@sdia.local", "0600", null))
                .expectSuccessfulHandlerExecution().expectEvents(new CustomerCreated("c1", "M", "Casa", "m@sdia.local", "0600", null));
    }
}

