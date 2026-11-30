package com.sdia.inventory.query;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
@RestController @RequestMapping("/api") @RequiredArgsConstructor
public class InventoryQueries {
    private final ProductRepository products;
    private final CategoryRepository categories;
    @GetMapping("/categories") public List<CategoryView> categories() { return categories.findAll(Sort.by("name")); }
    @GetMapping("/categories/{id}") public CategoryView category(@PathVariable String id) {
        return categories.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,"Category not found"));
    }
    @GetMapping("/products") public List<ProductView> products(@RequestParam(required=false) String categoryId) {
        return categoryId == null ? products.findAll(Sort.by("name")) : products.findByCategoryIdOrderByNameAsc(categoryId);
    }
    @GetMapping("/products/{id}") public ProductView product(@PathVariable String id) {
        return products.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,"Product not found"));
    }
}

