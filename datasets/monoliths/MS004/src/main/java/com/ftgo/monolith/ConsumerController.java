package com.ftgo.monolith;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

/** consumer service REST API. */
@RestController
@RequestMapping("/consumers")
public class ConsumerController {
  private final ConsumerService service;

  public ConsumerController(ConsumerService service) { this.service = service; }

  @PostMapping
  public Map<String, Object> create(@RequestBody CreateConsumerRequest request) {
    long id = service.create(request.name);
    Map<String, Object> r = new LinkedHashMap<>();
    r.put("consumerId", id);
    return r;
  }

  @GetMapping("/{consumerId}")
  public ResponseEntity<Map<String, Object>> get(@PathVariable long consumerId) {
    return service.findById(consumerId).map(name -> {
      Map<String, Object> r = new LinkedHashMap<>();
      r.put("consumerId", 0L);   // original GetConsumerResponse never fills consumerId
      r.put("name", name);
      return new ResponseEntity<>(r, HttpStatus.OK);
    }).orElseGet(() -> new ResponseEntity<>(HttpStatus.NOT_FOUND));
  }

  public static class CreateConsumerRequest {
    public PersonName name;
  }
}
