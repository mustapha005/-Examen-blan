package com.sdia.order.query;
import com.sdia.common.Access;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
@RestController @RequestMapping("/api/orders") @RequiredArgsConstructor
public class OrderQueries {
    private final OrderRepository orders;
    @GetMapping public List<OrderView> list(@AuthenticationPrincipal Jwt jwt) {
        return Access.admin(jwt) ? orders.findAllByOrderByOrderDateDesc()
                : orders.findByCustomerIdOrderByOrderDateDesc(Access.customerId(jwt));
    }
    @GetMapping("/{id}") public OrderView get(@PathVariable String id, @AuthenticationPrincipal Jwt jwt) {
        OrderView view = orders.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,"Order not found"));
        Access.customer(jwt, view.getCustomerId()); return view;
    }
}

