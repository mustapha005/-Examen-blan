package com.sdia.customer.command;

import static org.axonframework.modelling.command.AggregateLifecycle.apply;
import static com.sdia.common.Contracts.*;
import com.sdia.common.Rules;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.eventsourcing.EventSourcingHandler;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.spring.stereotype.Aggregate;

@Aggregate
public class CustomerAggregate {
    @AggregateIdentifier private String id;
    private String name;
    private String address;
    private String email;
    private String phone;

    protected CustomerAggregate() {}
    @CommandHandler
    public CustomerAggregate(CreateCustomer cmd) {
        validate(cmd.name(), cmd.address(), cmd.email(), cmd.phone());
        apply(new CustomerCreated(Rules.text(cmd.id(), "Id"), cmd.name(), cmd.address(), cmd.email(), cmd.phone(), cmd.ownerSubject()));
    }
    @CommandHandler
    public void handle(UpdateCustomer cmd) {
        validate(cmd.name(), cmd.address(), cmd.email(), cmd.phone());
        apply(new CustomerUpdated(id, cmd.name(), cmd.address(), cmd.email(), cmd.phone()));
    }
    @EventSourcingHandler
    public void on(CustomerCreated event) {
        id = event.id(); name = event.name(); address = event.address(); email = event.email(); phone = event.phone();
    }
    @EventSourcingHandler
    public void on(CustomerUpdated event) {
        name = event.name(); address = event.address(); email = event.email(); phone = event.phone();
    }
    private static void validate(String name, String address, String email, String phone) {
        Rules.text(name, "Name"); Rules.text(address, "Address"); Rules.text(phone, "Phone");
        Rules.require(Rules.text(email, "Email").matches("[^\\s@]+@[^\\s@]+\\.[^\\s@]+"), "Invalid email");
    }
}

