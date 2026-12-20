package com.ftgo.monolith;

import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;

/** restaurant service domain. Publishes RestaurantCreated to order, kitchen and delivery. */
@Service
public class RestaurantService {
  public static class MenuItem {
    public String id;
    public String name;
    public Money price;
    public MenuItem() {}
  }
  public static class RestaurantMenu {
    public List<MenuItem> menuItems;
    public RestaurantMenu() {}
  }
  public static class CreateRestaurantRequest {
    public String name;
    public Address address;
    public RestaurantMenu menu;
    public CreateRestaurantRequest() {}
  }
  public record Restaurant(long id, String name, RestaurantMenu menu) {}

  private final Map<Long, Restaurant> restaurants = new TreeMap<>();
  private long seq = 0;
  private final MessageBus bus;
  private final OrderService orders;
  private final KitchenService kitchen;
  private final DeliveryService delivery;

  public RestaurantService(MessageBus bus, OrderService orders, KitchenService kitchen, DeliveryService delivery) {
    this.bus = bus;
    this.orders = orders;
    this.kitchen = kitchen;
    this.delivery = delivery;
  }

  public Restaurant create(CreateRestaurantRequest req) {
    synchronized (MessageBus.TX) {
      ++seq;   // id is consumed even when the request later fails (hibernate sequence)
      // original: RestaurantCreated event rejects null menu / address (-> 500, nothing saved);
      // varchar(255) columns reject longer values (-> 500)
      if (req.menu == null) throw new NullPointerException("Null Menu");
      if (req.address == null) throw new NullPointerException("Null address");
      if (req.name != null && req.name.length() > 255) throw new IllegalStateException("Data too long for column 'name'");
      if (req.menu.menuItems != null) for (MenuItem mi : req.menu.menuItems)
        if (mi != null && ((mi.id != null && mi.id.length() > 255) || (mi.name != null && mi.name.length() > 255)))
          throw new IllegalStateException("Data too long for column");
      Restaurant r = new Restaurant(seq, req.name, req.menu);
      restaurants.put(r.id(), r);
      long id = r.id();
      // RestaurantCreated event, consumed by three services
      // propagated synchronously so replicas are ready as soon as the request returns
      try { orders.createMenu(id, req.name, req.menu.menuItems); } catch (RuntimeException e) { }
      try { kitchen.createMenu(id); } catch (RuntimeException e) { }
      try { delivery.createRestaurant(id, req.name, req.address); } catch (RuntimeException e) { }
      return r;
    }
  }

  public Optional<Restaurant> findById(long id) {
    synchronized (MessageBus.TX) { return Optional.ofNullable(restaurants.get(id)); }
  }
}
