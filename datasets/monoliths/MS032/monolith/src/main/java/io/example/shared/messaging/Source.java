package io.example.shared.messaging;

import org.springframework.messaging.MessageChannel;

/**
 * In-process replacement for the Spring Cloud Stream {@code Source} binding. Domain events sent to
 * {@link #output()} are delivered synchronously to the subscribed event bridges instead of a Kafka topic.
 */
public interface Source {

	MessageChannel output();
}
