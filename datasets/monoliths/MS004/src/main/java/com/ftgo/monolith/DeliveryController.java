package com.ftgo.monolith;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/** delivery service REST API. */
@RestController
public class DeliveryController {
  private final DeliveryService service;

  public DeliveryController(DeliveryService service) { this.service = service; }

  @PostMapping("/couriers/{courierId}/availability")
  public void updateCourierAvailability(@PathVariable long courierId, @RequestBody CourierAvailability availability) {
    service.updateAvailability(courierId, availability.available);
  }

  @GetMapping("/deliveries/{deliveryId}")
  public ResponseEntity<Map<String, Object>> getDeliveryStatus(@PathVariable long deliveryId) {
    return service.getDeliveryInfo(deliveryId).map(m -> new ResponseEntity<>(m, HttpStatus.OK))
            .orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  public static class CourierAvailability {
    public boolean available;
    public CourierAvailability() {}
  }
}
