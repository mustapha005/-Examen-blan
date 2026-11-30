package com.sdia.inventory.command;
import static com.sdia.common.Contracts.*;
import com.sdia.inventory.query.CategoryRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.math.BigDecimal;
import java.net.URI;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.springframework.http.*;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController @RequestMapping("/api") @RequiredArgsConstructor @PreAuthorize("hasRole('ADMIN')")
public class InventoryCommands {
    private final CommandGateway commands;
    private final CategoryRepository categories;
    public record CategoryInput(@NotBlank @Size(max=255) String name, @NotBlank @Size(max=255) String description) {}
    public record ProductInput(@NotBlank @Size(max=255) String name, @NotNull @DecimalMin("0.00") @Digits(integer=12,fraction=2) BigDecimal price,
            @Min(0) @Max(1000000000) int stockQuantity, ProductState state, @NotBlank String categoryId) {}
    public record StockInput(@Min(1) @Max(1000000000) int quantity) {}
    public record StateInput(@NotNull ProductState state) {}
    @PostMapping("/categories")
    public ResponseEntity<CommandReceipt> category(@Valid @RequestBody CategoryInput input) {
        String id = UUID.randomUUID().toString(); commands.sendAndWait(new CreateCategory(id, input.name(), input.description()));
        return accepted("categories", id);
    }
    @PostMapping("/products")
    public ResponseEntity<CommandReceipt> product(@Valid @RequestBody ProductInput input) {
        if (!categories.existsById(input.categoryId())) throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Category not found");
        String id = UUID.randomUUID().toString();
        ProductState state = input.state() == null ? (input.stockQuantity() > 0 ? ProductState.AVAILABLE : ProductState.OUT_OF_STOCK) : input.state();
        commands.sendAndWait(new CreateProduct(id, input.name(), input.price(), input.stockQuantity(), state, input.categoryId()));
        return accepted("products", id);
    }
    @PostMapping("/products/{id}/restock")
    public ResponseEntity<CommandReceipt> restock(@PathVariable String id, @Valid @RequestBody StockInput input) {
        commands.sendAndWait(new RestockProduct(id, input.quantity())); return accepted("products", id);
    }
    @PutMapping("/products/{id}/state")
    public ResponseEntity<CommandReceipt> state(@PathVariable String id, @Valid @RequestBody StateInput input) {
        commands.sendAndWait(new ChangeProductState(id, input.state())); return accepted("products", id);
    }
    private ResponseEntity<CommandReceipt> accepted(String type, String id) {
        return ResponseEntity.accepted().location(URI.create("/api/" + type + "/" + id))
                .body(new CommandReceipt(id, "Event stored; projection updates asynchronously"));
    }
}

