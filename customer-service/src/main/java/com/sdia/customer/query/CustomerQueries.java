package com.sdia.customer.query;
import com.sdia.common.Access;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
@RestController @RequestMapping("/api/customers") @RequiredArgsConstructor
public class CustomerQueries {
    private final CustomerRepository customers;
    @GetMapping
    public List<CustomerView> list(@AuthenticationPrincipal Jwt jwt) {
        return Access.admin(jwt) ? customers.findAll(Sort.by("name"))
                : customers.findById(Access.customerId(jwt)).map(List::of).orElseGet(List::of);
    }
    @GetMapping("/me")
    public CustomerView me(@AuthenticationPrincipal Jwt jwt) { return get(Access.customerId(jwt), jwt); }
    @GetMapping("/{id}")
    public CustomerView get(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        Access.customer(jwt, id);
        return customers.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Customer not found"));
    }
}

