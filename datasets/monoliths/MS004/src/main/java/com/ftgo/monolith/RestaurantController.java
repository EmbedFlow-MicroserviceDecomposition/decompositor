package com.ftgo.monolith;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * restaurant service REST API (GET /restaurants/{id} -> {id,name}).
 * The order-service and kitchen-service variants of GET /restaurants/{id} ({restaurantId}) clash on this
 * path and are served under /order-service/restaurants/{id} and /kitchen-service/restaurants/{id}.
 */
@RestController
public class RestaurantController {
  private final RestaurantService service;
  private final OrderService orders;
  private final KitchenService kitchen;

  public RestaurantController(RestaurantService service, OrderService orders, KitchenService kitchen) {
    this.service = service;
    this.orders = orders;
    this.kitchen = kitchen;
  }

  @PostMapping("/restaurants")
  public Map<String, Object> create(@RequestBody RestaurantService.CreateRestaurantRequest request) {
    RestaurantService.Restaurant r = service.create(request);
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("id", r.id());
    return m;
  }

  @GetMapping("/restaurants/{restaurantId}")
  public ResponseEntity<Map<String, Object>> get(@PathVariable long restaurantId) {
    return service.findById(restaurantId).map(r -> {
      Map<String, Object> m = new LinkedHashMap<>();
      m.put("id", r.id());
      if (r.name() != null) m.put("name", r.name());   // original mapper omits nulls
      return new ResponseEntity<>(m, HttpStatus.OK);
    }).orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  @GetMapping("/order-service/restaurants/{restaurantId}")
  public ResponseEntity<Map<String, Object>> getOrderServiceRestaurant(@PathVariable long restaurantId) {
    return orders.hasRestaurant(restaurantId) ? ok(restaurantId) : new ResponseEntity<>(HttpStatus.NOT_FOUND);
  }

  @GetMapping("/kitchen-service/restaurants/{restaurantId}")
  public ResponseEntity<Map<String, Object>> getKitchenRestaurant(@PathVariable long restaurantId) {
    return kitchen.hasRestaurant(restaurantId) ? ok(restaurantId) : new ResponseEntity<>(HttpStatus.NOT_FOUND);
  }

  private ResponseEntity<Map<String, Object>> ok(long id) {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("restaurantId", id);
    return new ResponseEntity<>(m, HttpStatus.OK);
  }
}
