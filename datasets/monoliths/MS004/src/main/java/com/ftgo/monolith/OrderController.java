package com.ftgo.monolith;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * order service REST API plus the api-gateway's GET /orders/{id} (which wins the path clash) and the
 * order-history service's GET /orders?consumerId=.
 */
@RestController
public class OrderController {
  private final OrderService orders;
  private final OrderHistoryService history;

  public OrderController(OrderService orders, OrderHistoryService history) {
    this.orders = orders;
    this.history = history;
  }

  public static class CreateOrderRequest {
    public long restaurantId;
    public long consumerId;
    public LocalDateTime deliveryTime;
    public List<OrderService.CreateItem> lineItems;
    public Address deliveryAddress;
    public CreateOrderRequest() {}
  }

  public static class ReviseOrderRequest {
    public List<OrderService.RevisedLineItem> revisedOrderLineItems;
    public ReviseOrderRequest() {}
  }

  // ---- order service
  @PostMapping("/orders")
  public Map<String, Object> create(@RequestBody CreateOrderRequest r) {
    long id = orders.createOrder(r.consumerId, r.restaurantId, r.deliveryTime, r.deliveryAddress, r.lineItems);
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("orderId", id);
    return m;
  }

  @PostMapping("/orders/{orderId}/cancel")
  public ResponseEntity<Map<String, Object>> cancel(@PathVariable long orderId) {
    return orders.cancel(orderId).map(v -> new ResponseEntity<>(orderBody(v), HttpStatus.OK))
            .orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  @PostMapping("/orders/{orderId}/revise")
  public ResponseEntity<Map<String, Object>> revise(@PathVariable long orderId, @RequestBody ReviseOrderRequest r) {
    return orders.revise(orderId, r.revisedOrderLineItems).map(v -> new ResponseEntity<>(orderBody(v), HttpStatus.OK))
            .orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  /** order-service variant of GET /orders/{id}; the public path is served by the gateway handler below. */
  @GetMapping("/order-service/orders/{orderId}")
  public ResponseEntity<Map<String, Object>> getOrderServiceOrder(@PathVariable long orderId) {
    return orders.find(orderId).map(v -> new ResponseEntity<>(orderBody(v), HttpStatus.OK))
            .orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  private Map<String, Object> orderBody(OrderService.OrderView v) {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("orderId", v.orderId());
    m.put("state", v.state());
    m.put("orderTotal", v.orderTotal());
    return m;
  }

  // ---- api gateway: GET /orders/{orderId}
  @GetMapping("/orders/{orderId}")
  public ResponseEntity<Map<String, Object>> getOrderDetails(@PathVariable String orderId) {
    long id;
    try {
      id = Long.parseLong(orderId);
    } catch (NumberFormatException e) {
      // order service answered 400, the gateway turns any non-OK/non-404 into a 500
      throw new IllegalStateException("Unknown 400 BAD_REQUEST");
    }
    return orders.find(id).map(v -> {
      Map<String, Object> info = new LinkedHashMap<>();
      info.put("orderId", Long.toString(v.orderId()));
      info.put("state", v.state().name());
      Map<String, Object> details = new LinkedHashMap<>();
      details.put("orderInfo", info);
      return new ResponseEntity<>(details, HttpStatus.OK);
    }).orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  // ---- order history service
  @GetMapping("/orders")
  public Map<String, Object> getOrders(@RequestParam(name = "consumerId") String consumerId) {
    List<Map<String, Object>> list = history.findByConsumer(consumerId).stream().map(this::historyBody).toList();
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("orders", list);
    m.put("startKey", null);
    return m;
  }

  /** order-history variant of GET /orders/{id}. */
  @GetMapping("/order-history/orders/{orderId}")
  public ResponseEntity<Map<String, Object>> getHistoryOrder(@PathVariable String orderId) {
    return history.findOrder(orderId).map(e -> new ResponseEntity<>(historyBody(e), HttpStatus.OK))
            .orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  private Map<String, Object> historyBody(OrderHistoryService.Entry e) {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("orderId", e.orderId);
    m.put("status", e.status);
    m.put("restaurantId", e.restaurantId);
    m.put("restaurantName", e.restaurantName);
    return m;
  }
}
