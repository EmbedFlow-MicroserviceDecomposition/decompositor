package com.ftgo.monolith;

import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.*;

/** delivery service domain. */
@Service
public class DeliveryService {
  public enum DeliveryState { CANCELLED, SCHEDULED, PENDING }

  record Action(String type, long deliveryId, Address address, LocalDateTime time) {}

  static class Courier {
    long id;
    Boolean available;
    List<Action> actions = new LinkedList<>();
  }

  static class Delivery {
    long id;
    DeliveryState state = DeliveryState.PENDING;
    Address pickupAddress;
    Address deliveryAddress;
    Long assignedCourier;
  }

  private final Map<Long, Address> restaurants = new HashMap<>();
  private final Map<Long, Delivery> deliveries = new TreeMap<>();
  private final Map<Long, Courier> couriers = new TreeMap<>();
  private final Random random = new Random();

  public void createRestaurant(long id, String name, Address address) {
    restaurants.put(id, address);
  }

  public void createDelivery(long orderId, long restaurantId, Address deliveryAddress) {
    if (!restaurants.containsKey(restaurantId)) throw new NoSuchElementException("No value present");
    Delivery d = new Delivery();
    d.id = orderId;
    d.pickupAddress = restaurants.get(restaurantId);
    d.deliveryAddress = deliveryAddress;
    deliveries.put(orderId, d);
  }

  public void scheduleDelivery(long orderId, LocalDateTime readyBy) {
    Delivery d = deliveries.get(orderId);
    if (d == null) throw new NoSuchElementException("No value present");
    List<Courier> available = couriers.values().stream().filter(c -> Boolean.TRUE.equals(c.available)).toList();
    Courier c = available.get(random.nextInt(available.size()));   // throws if none available
    c.actions.add(new Action("PICKUP", d.id, d.pickupAddress, readyBy));
    c.actions.add(new Action("DROPOFF", d.id, d.deliveryAddress, readyBy.plusMinutes(30)));
    d.state = DeliveryState.SCHEDULED;
    d.assignedCourier = c.id;
  }

  public void cancelDelivery(long orderId) {
    Delivery d = deliveries.get(orderId);
    if (d == null) throw new NoSuchElementException("No value present");
    Long courierId = d.assignedCourier;
    d.state = DeliveryState.CANCELLED;
    d.assignedCourier = null;
    if (courierId != null) {
      couriers.get(courierId).actions.removeIf(a -> a.deliveryId() == orderId);
    }
  }

  public void updateAvailability(long courierId, boolean available) {
    synchronized (MessageBus.TX) {
      Courier c = couriers.computeIfAbsent(courierId, id -> {
        Courier n = new Courier();
        n.id = id;
        return n;
      });
      c.available = available;
    }
  }

  public Optional<Map<String, Object>> getDeliveryInfo(long deliveryId) {
    synchronized (MessageBus.TX) {
      Delivery d = deliveries.get(deliveryId);
      if (d == null) return Optional.empty();
      List<Map<String, Object>> actions = new ArrayList<>();
      if (d.assignedCourier != null) {
        for (Action a : couriers.get(d.assignedCourier).actions) {
          if (a.deliveryId() == deliveryId) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("type", a.type());
            actions.add(m);
          }
        }
      }
      Map<String, Object> info = new LinkedHashMap<>();
      info.put("id", d.id);
      info.put("state", d.state.name());
      Map<String, Object> r = new LinkedHashMap<>();
      r.put("deliveryInfo", info);
      r.put("assignedCourier", d.assignedCourier);
      r.put("courierActions", actions);
      return Optional.of(r);
    }
  }
}
