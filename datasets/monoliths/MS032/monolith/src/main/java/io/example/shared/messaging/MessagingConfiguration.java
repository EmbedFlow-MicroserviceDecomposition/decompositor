package io.example.shared.messaging;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.support.ExecutorSubscribableChannel;

/**
 * Wires the in-process message channel that replaces the Kafka {@code user} and {@code friend} topics.
 */
@Configuration
public class MessagingConfiguration {

	@Bean
	public ExecutorSubscribableChannel domainEventChannel(UserEventBridge userEventBridge,
			FriendEventBridge friendEventBridge) {
		// No executor: subscribers run on the sending thread
		ExecutorSubscribableChannel channel = new ExecutorSubscribableChannel();
		channel.subscribe(userEventBridge);
		channel.subscribe(friendEventBridge);
		return channel;
	}

	@Bean
	public Source source(ExecutorSubscribableChannel domainEventChannel) {
		return () -> domainEventChannel;
	}
}
