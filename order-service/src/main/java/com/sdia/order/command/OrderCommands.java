package com.sdia.order.command;

import static com.sdia.common.Contracts.*;
import com.sdia.common.Access;
import com.sdia.common.Rules;
import com.sdia.order.query.OrderRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.math.BigDecimal;
import java.net.URI;
import java.time.Instant;
import java.time.LocalDate;
import java.util.*;
import lombok.RequiredArgsConstructor;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;

@RestController @RequestMapping("/api/orders")
public class OrderCommands {
    private final CommandGateway commands;
    private final OrderRepository orders;
    private final RestClient customerApi;
    private final RestClient inventoryApi;
    public OrderCommands(CommandGateway commands, OrderRepository orders,
            @Value("${services.customer-url:http://localhost:8081}") String customerUrl,
            @Value("${services.inventory-url:http://localhost:8082}") String inventoryUrl) {
        this.commands = commands; this.orders = orders;
        customerApi = RestClient.create(customerUrl); inventoryApi = RestClient.create(inventoryUrl);
    }
    public record LineInput(@NotBlank String productId, @Min(1) @Max(1000000) int quantity,
            @NotNull @DecimalMin("0") @DecimalMax(value="1",inclusive=false) @Digits(integer=1,fraction=6) BigDecimal discount) {}
    public record OrderInput(@NotBlank String customerId, @NotNull @FutureOrPresent LocalDate deliveryDate,
            @NotBlank @Size(max=255) String deliveryAddress, @NotEmpty @Size(max=100) List<@Valid LineInput> lines) {}
    public record StatusInput(@NotNull OrderStatus status) {}
    public record ProductSnapshot(String id, String name, BigDecimal price, int stockQuantity, ProductState state, String categoryId) {}

    @PostMapping
    public ResponseEntity<CommandReceipt> create(@Valid @RequestBody OrderInput input, @AuthenticationPrincipal Jwt jwt) {
        Access.customer(jwt, input.customerId());
        String bearer = "Bearer " + jwt.getTokenValue();
        customerApi.get().uri("/api/customers/{id}", input.customerId()).header(HttpHeaders.AUTHORIZATION, bearer)
                .retrieve().toBodilessEntity();
        List<Line> lines = new ArrayList<>(); Set<String> unique = new HashSet<>();
        for (LineInput line : input.lines()) {
            Rules.require(unique.add(line.productId()), "Use one line per product");
            ProductSnapshot product = inventoryApi.get().uri("/api/products/{id}", line.productId())
                    .header(HttpHeaders.AUTHORIZATION, bearer).retrieve().body(ProductSnapshot.class);
            Rules.require(product != null && product.state() == ProductState.AVAILABLE, "Product is unavailable");
            BigDecimal total = Rules.lineTotal(line.quantity(), product.price(), line.discount());
            lines.add(new Line(UUID.randomUUID().toString(), product.id(), product.name(), line.quantity(),
                    product.price(), line.discount(), total));
        }
        BigDecimal total = lines.stream().map(Line::lineTotal).reduce(BigDecimal.ZERO, BigDecimal::add);
        String id = UUID.randomUUID().toString();
        commands.sendAndWait(new CreateOrder(id, input.customerId(), Instant.now(), input.deliveryDate(), input.deliveryAddress(), lines, total));
        return accepted(id);
    }
    @PostMapping("/{id}/activate")
    public ResponseEntity<CommandReceipt> activate(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        checkOwner(id, jwt); commands.sendAndWait(new RequestOrderActivation(id, UUID.randomUUID().toString())); return accepted(id);
    }
    @PostMapping("/{id}/abandon")
    public ResponseEntity<CommandReceipt> abandon(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        checkOwner(id, jwt); commands.sendAndWait(new ChangeOrderStatus(id, OrderStatus.ABANDONED)); return accepted(id);
    }
    @PutMapping("/{id}/status")
    public ResponseEntity<CommandReceipt> status(@PathVariable String id, @Valid @RequestBody StatusInput input, @AuthenticationPrincipal Jwt jwt) {
        checkOwner(id, jwt);
        if (input.status() == OrderStatus.ACTIVATED) return activate(id, jwt);
        if (input.status() != OrderStatus.ABANDONED && !Access.admin(jwt)) throw new AccessDeniedException("ADMIN required to fulfill orders");
        commands.sendAndWait(new ChangeOrderStatus(id, input.status())); return accepted(id);
    }
    private void checkOwner(String id, Jwt jwt) {
        var view = orders.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Order not found"));
        Access.customer(jwt, view.getCustomerId());
    }
    private ResponseEntity<CommandReceipt> accepted(String id) {
        return ResponseEntity.accepted().location(URI.create("/api/orders/" + id))
                .body(new CommandReceipt(id, "Event stored; stock activation and projections are asynchronous"));
    }
}

