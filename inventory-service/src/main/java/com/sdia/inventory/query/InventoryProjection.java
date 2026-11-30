package com.sdia.inventory.query;
import static com.sdia.common.Contracts.*;
import lombok.RequiredArgsConstructor;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.eventhandling.EventHandler;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
@Component @Transactional @RequiredArgsConstructor @ProcessingGroup("inventory-projection")
public class InventoryProjection {
    private final ProductRepository products;
    private final CategoryRepository categories;
    @EventHandler public void on(CategoryCreated event) {
        CategoryView view = new CategoryView(); view.setId(event.id()); view.setName(event.name());
        view.setDescription(event.description()); categories.save(view);
    }
    @EventHandler public void on(ProductCreated event) {
        ProductView view = new ProductView(); view.setId(event.id()); view.setName(event.name()); view.setPrice(event.price());
        view.setCategoryId(event.categoryId()); view.setState(event.state()); view.setStockQuantity(event.stockQuantity()); products.save(view);
    }
    @EventHandler public void on(StockReserved event) {
        ProductView view = products.findById(event.productId()).orElseThrow();
        view.setStockQuantity(view.getStockQuantity() - event.quantity());
        if (view.getStockQuantity() == 0) view.setState(ProductState.OUT_OF_STOCK);
        products.save(view);
    }
    @EventHandler public void on(StockReleased event) { addStock(event.productId(), event.quantity()); }
    @EventHandler public void on(ProductRestocked event) { addStock(event.id(), event.quantity()); }
    @EventHandler public void on(ProductStateChanged event) {
        ProductView view = products.findById(event.id()).orElseThrow(); view.setState(event.state()); products.save(view);
    }
    private void addStock(String id, int quantity) {
        ProductView view = products.findById(id).orElseThrow(); view.setStockQuantity(view.getStockQuantity() + quantity);
        if (view.getState() == ProductState.OUT_OF_STOCK) view.setState(ProductState.AVAILABLE);
        products.save(view);
    }
}

