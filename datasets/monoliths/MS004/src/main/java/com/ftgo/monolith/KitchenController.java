package com.ftgo.monolith;

import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;

/** kitchen service REST API. */
@RestController
public class KitchenController {
  private final KitchenService service;

  public KitchenController(KitchenService service) { this.service = service; }

  @PostMapping({"/tickets/{ticketId}/accept", "/kitchen-service/tickets/{ticketId}/accept"})
  public void acceptTicket(@PathVariable long ticketId, @RequestBody TicketAcceptance body) {
    service.accept(ticketId, body.readyBy);
  }

  public static class TicketAcceptance {
    public LocalDateTime readyBy;
    public TicketAcceptance() {}
  }
}
