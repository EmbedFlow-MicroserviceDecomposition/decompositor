package com.ftgo.monolith;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * shared: replaces Kafka + CDC. A single FIFO worker delivers domain events and saga commands/replies
 * asynchronously (after the HTTP request that caused them has completed), preserving order.
 */
@Component
public class MessageBus {
  private static final Logger log = LoggerFactory.getLogger(MessageBus.class);
  /** Global lock standing in for per-service database transactions. */
  public static final Object TX = new Object();

  private final ExecutorService worker = Executors.newSingleThreadExecutor(r -> {
    Thread t = new Thread(r, "message-bus");
    t.setDaemon(true);
    return t;
  });
  private final long delayMs;

  public MessageBus(@Value("${monolith.bus.delay-ms:25}") long delayMs) {
    this.delayMs = delayMs;
  }

  public void send(Runnable handler) {
    worker.submit(() -> {
      try {
        if (delayMs > 0) Thread.sleep(delayMs);
        synchronized (TX) {
          handler.run();
        }
      } catch (Throwable t) {
        log.error("message handler failed", t);
      }
    });
  }
}
