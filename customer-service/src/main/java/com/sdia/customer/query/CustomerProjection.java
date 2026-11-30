package com.sdia.customer.query;
import static com.sdia.common.Contracts.*;
import lombok.RequiredArgsConstructor;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.eventhandling.EventHandler;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
@Component @RequiredArgsConstructor @Transactional @ProcessingGroup("customer-projection")
public class CustomerProjection {
    private final CustomerRepository customers;
    @EventHandler
    public void on(CustomerCreated event) {
        CustomerView view = new CustomerView();
        view.setId(event.id()); view.setName(event.name()); view.setAddress(event.address());
        view.setEmail(event.email()); view.setPhone(event.phone()); view.setOwnerSubject(event.ownerSubject());
        customers.save(view);
    }
    @EventHandler
    public void on(CustomerUpdated event) {
        CustomerView view = customers.findById(event.id()).orElseThrow();
        view.setName(event.name()); view.setAddress(event.address()); view.setEmail(event.email()); view.setPhone(event.phone());
        customers.save(view);
    }
}

