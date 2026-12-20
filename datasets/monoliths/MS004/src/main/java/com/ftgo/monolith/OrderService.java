package com.ftgo.monolith;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.*;

/** order service domain, including the create / cancel / revise sagas (run in-process on the message bus). */
@Service
public class OrderService {
  private static final Logger log = LoggerFactory.getLogger(OrderService.class);

  public enum OrderState { APPROVAL_PENDING, APPROVED, REJECTED, CANCEL_PENDING, CANCELLED, REVISION_PENDING }

  public static class LineItem {
    public int quantity;
    public String menuItemId;
    public String name;
    public Money price;
    LineItem(String menuItemId, String name, Money price, int quantity) {
      this.menuItemId = menuItemId;
      this.name = name;
      this.price = price;
      this.quantity = quantity;
    }
    Money total() { return price.multiply(quantity); }
    Money deltaForChangedQuantity(int newQuantity) { return price.multiply(newQuantity - quantity); }
  }

  public static class Order {
    long id;
    OrderState state = OrderState.APPROVAL_PENDING;
    long consumerId;
    long restaurantId;
    List<LineItem> lineItems;
    LocalDateTime deliveryTime;
    Address deliveryAddress;
    final Money orderMinimum = new Money(Integer.MAX_VALUE);

    Money orderTotal() {
      return lineItems.stream().map(LineItem::total).reduce(Money.ZERO, Money::add);
    }
  }

  public static class RevisedLineItem {
    public int quantity;
    public String menuItemId;
    public RevisedLineItem() {}
  }

  public record MenuEntry(String id, String name, Money price) {}
  record OrderRestaurant(long id, String name, List<MenuEntry> menu) {}
  public record OrderView(long orderId, OrderState state, Money orderTotal) {}

  private final Map<Long, Order> orders = new TreeMap<>();
  private final Map<Long, OrderRestaurant> restaurants = new HashMap<>();
  private long seq = 0;

  private final MessageBus bus;
  private final ConsumerService consumers;
  private final KitchenService kitchen;
  private final AccountingService accounting;
  private final OrderHistoryService history;
  private final DeliveryService delivery;

  public OrderService(MessageBus bus, ConsumerService consumers, KitchenService kitchen, AccountingService accounting,
                      OrderHistoryService history, DeliveryService delivery) {
    this.bus = bus;
    this.consumers = consumers;
    this.kitchen = kitchen;
    this.accounting = accounting;
    this.history = history;
    this.delivery = delivery;
  }

  // ---------------------------------------------------------------- restaurant replica
  public void createMenu(long id, String name, List<RestaurantService.MenuItem> items) {
    List<MenuEntry> menu = new ArrayList<>();
    for (RestaurantService.MenuItem mi : items) menu.add(new MenuEntry(mi.id, mi.name, new Money(mi.price.asString())));
    restaurants.put(id, new OrderRestaurant(id, name, menu));
  }

  public boolean hasRestaurant(long id) {
    synchronized (MessageBus.TX) { return restaurants.containsKey(id); }
  }

  // ---------------------------------------------------------------- queries
  public Optional<OrderView> find(long orderId) {
    synchronized (MessageBus.TX) {
      Order o = orders.get(orderId);
      return o == null ? Optional.empty() : Optional.of(view(o));
    }
  }

  private OrderView view(Order o) { return new OrderView(o.id, o.state, o.orderTotal()); }

  // ---------------------------------------------------------------- REST operations
  public long createOrder(long consumerId, long restaurantId, LocalDateTime deliveryTime, Address address,
                          List<CreateItem> items) {
    synchronized (MessageBus.TX) {
      OrderRestaurant restaurant = restaurants.get(restaurantId);
      if (restaurant == null) throw new RuntimeException("Restaurant not found with id " + restaurantId);
      List<LineItem> lineItems = new ArrayList<>();
      for (CreateItem li : items) {
        MenuEntry mi = restaurant.menu().stream().filter(m -> m.id().equals(li.menuItemId)).findFirst()
                .orElseThrow(() -> new RuntimeException("Invalid menu item id " + li.menuItemId));
        lineItems.add(new LineItem(li.menuItemId, mi.name(), mi.price(), li.quantity));
      }
      Order o = new Order();
      o.id = ++seq;
      o.consumerId = consumerId;
      o.restaurantId = restaurantId;
      o.lineItems = lineItems;
      o.deliveryTime = deliveryTime;
      o.deliveryAddress = address;
      orders.put(o.id, o);
      long orderId = o.id;
      String restaurantName = restaurant.name();
      // OrderCreatedEvent -> delivery service and order history service
      bus.send(() -> delivery.createDelivery(orderId, restaurantId, address));
      bus.send(() -> history.addOrder(Long.toString(orderId), Long.toString(consumerId), restaurantId, restaurantName));
      // CreateOrderSaga starts
      bus.send(() -> createSagaValidateConsumer(orderId));
      return orderId;
    }
  }

  public static class CreateItem {
    public String menuItemId;
    public int quantity;
    public CreateItem() {}
  }

  /** Returns the order as it is when the request is handled (saga effects appear later). */
  public Optional<OrderView> cancel(long orderId) {
    synchronized (MessageBus.TX) {
      Order o = orders.get(orderId);
      if (o == null) return Optional.empty();
      OrderView v = view(o);
      long consumerId = o.consumerId;
      bus.send(() -> cancelSagaBegin(orderId, consumerId));
      return Optional.of(v);
    }
  }

  public Optional<OrderView> revise(long orderId, List<RevisedLineItem> revision) {
    synchronized (MessageBus.TX) {
      Order o = orders.get(orderId);
      if (o == null) return Optional.empty();
      OrderView v = view(o);
      long consumerId = o.consumerId;
      bus.send(() -> reviseSagaBegin(orderId, consumerId, revision));
      return Optional.of(v);
    }
  }

  // ---------------------------------------------------------------- order state transitions
  private Order get(long orderId) {
    Order o = orders.get(orderId);
    if (o == null) throw new RuntimeException("Order not found" + orderId);
    return o;
  }

  private static RuntimeException unsupported(Object state) {
    return new RuntimeException("current state: " + state);
  }

  private void noteApproved(long id) {
    Order o = get(id);
    if (o.state != OrderState.APPROVAL_PENDING) throw unsupported(o.state);
    o.state = OrderState.APPROVED;
    bus.send(() -> history.updateState(Long.toString(id), "APPROVED"));   // OrderAuthorized
  }

  private void noteRejected(long id) {
    Order o = get(id);
    if (o.state != OrderState.APPROVAL_PENDING) throw unsupported(o.state);
    o.state = OrderState.REJECTED;
    bus.send(() -> history.updateState(Long.toString(id), "REJECTED"));   // OrderRejected
  }

  private void beginCancel(long id) {
    Order o = get(id);
    if (o.state != OrderState.APPROVED) throw unsupported(o.state);
    o.state = OrderState.CANCEL_PENDING;
  }

  private void undoCancel(long id) {
    Order o = get(id);
    if (o.state != OrderState.CANCEL_PENDING) throw unsupported(o.state);
    o.state = OrderState.APPROVED;
  }

  private void noteCancelled(long id) {
    Order o = get(id);
    if (o.state != OrderState.CANCEL_PENDING) throw unsupported(o.state);
    o.state = OrderState.CANCELLED;
    bus.send(() -> history.updateState(Long.toString(id), "CANCELLED"));   // OrderCancelled
  }

  private Money changeToOrderTotal(Order o, List<RevisedLineItem> revision) {
    Money sum = Money.ZERO;
    for (RevisedLineItem item : revision) {
      LineItem li = o.lineItems.stream().filter(x -> x.menuItemId.equals(item.menuItemId)).findFirst().get();
      sum = sum.add(li.deltaForChangedQuantity(item.quantity));
    }
    return sum;
  }

  /** returns the new order total */
  private Money beginRevise(long id, List<RevisedLineItem> revision) {
    Order o = get(id);
    if (o.state != OrderState.APPROVED) throw unsupported(o.state);
    Money current = o.orderTotal();
    Money newTotal = current.add(changeToOrderTotal(o, revision));
    if (newTotal.isGreaterThanOrEqual(o.orderMinimum)) throw new IllegalStateException("order minimum not met");
    o.state = OrderState.REVISION_PENDING;
    return newTotal;
  }

  private void rejectRevision(long id) {
    Order o = get(id);
    if (o.state != OrderState.REVISION_PENDING) throw unsupported(o.state);
    o.state = OrderState.APPROVED;
  }

  private void confirmRevision(long id, List<RevisedLineItem> revision) {
    Order o = get(id);
    if (o.state != OrderState.REVISION_PENDING) throw unsupported(o.state);
    changeToOrderTotal(o, revision);   // evaluated (and may throw) as in the original
    if (revision != null && revision.size() > 0) {
      // compute everything first so that a failure leaves the order untouched (transaction rollback)
      Map<LineItem, Integer> newQuantities = new LinkedHashMap<>();
      for (LineItem li : o.lineItems) {
        int q = revision.stream().filter(r -> Objects.equals(li.menuItemId, r.menuItemId)).map(r -> r.quantity)
                .findFirst().orElseThrow(() -> new IllegalArgumentException("menu item id not found."));
        newQuantities.put(li, q);
      }
      newQuantities.forEach((li, q) -> li.quantity = q);
    }
    o.state = OrderState.APPROVED;
  }

  // ---------------------------------------------------------------- CreateOrderSaga
  private void createSagaValidateConsumer(long orderId) {
    Order o = get(orderId);
    if (consumers.exists(o.consumerId)) {
      bus.send(() -> createSagaCreateTicket(orderId));
    } else {
      bus.send(() -> noteRejected(orderId));   // compensation: RejectOrderCommand
    }
  }

  private void createSagaCreateTicket(long orderId) {
    kitchen.createTicket(orderId);
    bus.send(() -> createSagaAuthorize(orderId));
  }

  private void createSagaAuthorize(long orderId) {
    accounting.requireAccount(get(orderId).consumerId);
    bus.send(() -> createSagaConfirmTicket(orderId));
  }

  private void createSagaConfirmTicket(long orderId) {
    kitchen.confirmCreateTicket(orderId);
    bus.send(() -> noteApproved(orderId));
  }

  // ---------------------------------------------------------------- CancelOrderSaga
  private void cancelSagaBegin(long orderId, long consumerId) {
    try {
      beginCancel(orderId);
    } catch (RuntimeException e) {
      log.info("cancel saga for order {} ends: {}", orderId, e.getMessage());   // nothing to compensate
      return;
    }
    bus.send(() -> cancelSagaTicket(orderId, consumerId));
  }

  private void cancelSagaTicket(long orderId, long consumerId) {
    try {
      kitchen.cancelTicket(orderId);
    } catch (RuntimeException e) {
      bus.send(() -> undoCancel(orderId));
      return;
    }
    bus.send(() -> cancelSagaReverseAuth(orderId, consumerId));
  }

  private void cancelSagaReverseAuth(long orderId, long consumerId) {
    try {
      accounting.requireAccount(consumerId);
    } catch (RuntimeException e) {
      bus.send(() -> {
        kitchen.undoCancel(orderId);
        bus.send(() -> undoCancel(orderId));
      });
      return;
    }
    bus.send(() -> cancelSagaConfirmTicket(orderId));
  }

  private void cancelSagaConfirmTicket(long orderId) {
    kitchen.confirmCancelTicket(orderId);
    bus.send(() -> noteCancelled(orderId));
  }

  // ---------------------------------------------------------------- ReviseOrderSaga
  private void reviseSagaBegin(long orderId, long consumerId, List<RevisedLineItem> revision) {
    try {
      beginRevise(orderId, revision);
    } catch (RuntimeException e) {
      log.info("revise saga for order {} ends: {}", orderId, e.toString());
      return;
    }
    bus.send(() -> reviseSagaTicket(orderId, consumerId, revision));
  }

  private void reviseSagaTicket(long orderId, long consumerId, List<RevisedLineItem> revision) {
    try {
      kitchen.beginReviseOrder(orderId);
    } catch (RuntimeException e) {
      bus.send(() -> rejectRevision(orderId));
      return;
    }
    bus.send(() -> reviseSagaAuthorize(orderId, consumerId, revision));
  }

  private void reviseSagaAuthorize(long orderId, long consumerId, List<RevisedLineItem> revision) {
    try {
      accounting.requireAccount(consumerId);
    } catch (RuntimeException e) {
      bus.send(() -> {
        kitchen.undoBeginReviseOrder(orderId);
        bus.send(() -> rejectRevision(orderId));
      });
      return;
    }
    bus.send(() -> reviseSagaConfirmTicket(orderId, revision));
  }

  private void reviseSagaConfirmTicket(long orderId, List<RevisedLineItem> revision) {
    kitchen.confirmReviseTicket(orderId);
    bus.send(() -> reviseSagaConfirmOrder(orderId, revision));
  }

  private void reviseSagaConfirmOrder(long orderId, List<RevisedLineItem> revision) {
    try {
      confirmRevision(orderId, revision);
    } catch (RuntimeException e) {
      // compensation: UndoBeginReviseTicket first; the ticket is no longer REVISION_PENDING, so that
      // compensation fails and the saga halts, leaving the order in REVISION_PENDING (as in the original).
      log.info("revise saga for order {} failed at confirm: {}", orderId, e.toString());
      bus.send(() -> {
        kitchen.undoBeginReviseOrder(orderId);
        bus.send(() -> rejectRevision(orderId));
      });
    }
  }
}
