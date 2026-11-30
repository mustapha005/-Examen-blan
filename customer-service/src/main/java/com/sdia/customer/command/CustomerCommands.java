package com.sdia.customer.command;

import static com.sdia.common.Contracts.*;
import com.sdia.common.Access;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.net.URI;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;

@RestController @RequestMapping("/api/customers") @RequiredArgsConstructor
public class CustomerCommands {
    private final CommandGateway commands;
    public record CustomerInput(@NotBlank @Size(max=255) String name, @NotBlank @Size(max=255) String address,
            @NotBlank @Email @Size(max=255) String email, @NotBlank @Size(max=255) String phone) {}
    @PostMapping @PreAuthorize("hasRole('ADMIN')")
    public ResponseEntity<CommandReceipt> create(@Valid @RequestBody CustomerInput input) {
        return create(UUID.randomUUID().toString(), input, null);
    }
    @PostMapping("/me")
    public ResponseEntity<CommandReceipt> createOwn(@Valid @RequestBody CustomerInput input, @AuthenticationPrincipal Jwt jwt) {
        return create(Access.customerId(jwt), input, jwt.getSubject());
    }
    @PutMapping("/{id}")
    public ResponseEntity<CommandReceipt> update(@PathVariable String id, @Valid @RequestBody CustomerInput input, @AuthenticationPrincipal Jwt jwt) {
        Access.customer(jwt, id);
        commands.sendAndWait(new UpdateCustomer(id, input.name(), input.address(), input.email(), input.phone()));
        return accepted(id);
    }
    private ResponseEntity<CommandReceipt> create(String id, CustomerInput input, String subject) {
        commands.sendAndWait(new CreateCustomer(id, input.name(), input.address(), input.email(), input.phone(), subject));
        return accepted(id);
    }
    private ResponseEntity<CommandReceipt> accepted(String id) {
        return ResponseEntity.accepted().location(URI.create("/api/customers/" + id))
                .body(new CommandReceipt(id, "Event stored; query projection updates asynchronously"));
    }
}

