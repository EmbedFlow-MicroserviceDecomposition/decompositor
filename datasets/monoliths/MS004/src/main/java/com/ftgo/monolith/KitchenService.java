package com.ftgo.monolith;

import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/** kitchen service domain. */
@Service
public class KitchenService {
  public enum TicketState {
    CREATE_PENDING, AWAITING_ACCEPTANCE, ACCEPTED, PREPARING, READY_FOR_PICKUP, PICKED_UP, CANCEL_PENDING, CANCELLED, REVISION_PENDING
  }

  public static class Ticket {
    long id;
    TicketState state = TicketState.CREATE_PENDING;
    TicketState previousState;
    LocalDateTime readyBy;
    LocalDateTime acceptTime;
  }

  private final Map<Long, Ticket> tickets = new TreeMap<>();
  private final Set<Long> restaurants = new HashSet<>();
  private final MessageBus bus;
  private final DeliveryService delivery;

  public KitchenService(MessageBus bus, DeliveryService delivery) {
    this.bus = bus;
    this.delivery = delivery;
  }

  public void createMenu(long restaurantId) {
    restaurants.add(restaurantId);
  }

  public boolean hasRestaurant(long id) {
    synchronized (MessageBus.TX) { return restaurants.contains(id); }
  }

  private Ticket find(long ticketId) {
    Ticket t = tickets.get(ticketId);
    if (t == null) throw new RuntimeException("Ticket not found: " + ticketId);
    return t;
  }

  private static RuntimeException unsupported(Object state) {
    return new RuntimeException("current state: " + state);
  }

  /** POST /tickets/{id}/accept. Note: the original never moves the ticket to ACCEPTED. */
  public void accept(long ticketId, LocalDateTime readyBy) {
    synchronized (MessageBus.TX) {
      Ticket t = find(ticketId);
      if (t.state != TicketState.AWAITING_ACCEPTANCE) throw unsupported(t.state);
      LocalDateTime now = LocalDateTime.now();
      if (!now.isBefore(readyBy))   // NPE for null readyBy, like the original
        throw new IllegalArgumentException("readyBy " + readyBy + " is not after now " + now);
      t.acceptTime = now;
      t.readyBy = readyBy;
      bus.send(() -> delivery.scheduleDelivery(ticketId, readyBy));   // TicketAcceptedEvent
    }
  }

  // ---- saga command handlers ----
  public void createTicket(long orderId) {
    Ticket t = new Ticket();
    t.id = orderId;
    tickets.put(orderId, t);
  }

  public void confirmCreateTicket(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state != TicketState.CREATE_PENDING) throw unsupported(t.state);
    t.state = TicketState.AWAITING_ACCEPTANCE;
  }

  public void cancelTicket(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state == TicketState.AWAITING_ACCEPTANCE || t.state == TicketState.ACCEPTED) {
      t.previousState = t.state;
      t.state = TicketState.CANCEL_PENDING;
    } else throw unsupported(t.state);
  }

  public void confirmCancelTicket(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state != TicketState.CANCEL_PENDING) throw unsupported(t.state);
    t.state = TicketState.CANCELLED;
    bus.send(() -> delivery.cancelDelivery(ticketId));   // TicketCancelled event
  }

  public void undoCancel(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state != TicketState.CANCEL_PENDING) throw unsupported(t.state);
    t.state = t.previousState;
  }

  public void beginReviseOrder(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state == TicketState.AWAITING_ACCEPTANCE || t.state == TicketState.ACCEPTED) {
      t.previousState = t.state;
      t.state = TicketState.REVISION_PENDING;
    } else throw unsupported(t.state);
  }

  public void undoBeginReviseOrder(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state != TicketState.REVISION_PENDING) throw unsupported(t.state);
    t.state = t.previousState;
  }

  public void confirmReviseTicket(long ticketId) {
    Ticket t = find(ticketId);
    if (t.state != TicketState.REVISION_PENDING) throw unsupported(t.state);
    t.state = t.previousState;
  }
}
