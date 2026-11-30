package com.sdia.inventory.command;
import static com.sdia.common.Contracts.*;
import static org.axonframework.modelling.command.AggregateLifecycle.apply;
import com.sdia.common.Rules;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.eventsourcing.EventSourcingHandler;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.spring.stereotype.Aggregate;
@Aggregate
public class CategoryAggregate {
    @AggregateIdentifier private String id;
    protected CategoryAggregate() {}
    @CommandHandler
    public CategoryAggregate(CreateCategory cmd) {
        apply(new CategoryCreated(Rules.text(cmd.id(), "Id"), Rules.text(cmd.name(), "Name"),
                Rules.text(cmd.description(), "Description")));
    }
    @EventSourcingHandler public void on(CategoryCreated event) { id = event.id(); }
}

