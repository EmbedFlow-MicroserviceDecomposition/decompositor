package io.example.shared.messaging;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.example.recommendation.domain.friend.FriendEvent;
import io.example.recommendation.domain.friend.FriendProcessor;
import org.springframework.messaging.Message;
import org.springframework.messaging.MessageHandler;
import org.springframework.messaging.support.MessageBuilder;
import org.springframework.stereotype.Component;
import reactor.util.Logger;
import reactor.util.Loggers;

/**
 * Replaces the Kafka {@code friend} topic: converts friend events emitted by the friend module into the
 * recommendation module's {@link FriendEvent} (as the JSON round trip through Kafka did) and hands them to
 * {@link FriendProcessor}. Consumer failures are logged and never reach the producer, as with the broker.
 */
@Component
public class FriendEventBridge implements MessageHandler {

	private final Logger logger = Loggers.getLogger(FriendEventBridge.class);
	private final ObjectMapper objectMapper;
	private final FriendProcessor friendProcessor;

	public FriendEventBridge(ObjectMapper objectMapper, FriendProcessor friendProcessor) {
		this.objectMapper = objectMapper;
		this.friendProcessor = friendProcessor;
	}

	@Override
	public void handleMessage(Message<?> message) {
		if (!(message.getPayload() instanceof io.example.friend.domain.friend.FriendEvent)) {
			return;
		}
		try {
			FriendEvent event = objectMapper.convertValue(message.getPayload(), FriendEvent.class);
			friendProcessor.apply(MessageBuilder.withPayload(event).copyHeaders(message.getHeaders()).build());
		} catch (Exception ex) {
			logger.error("Failed to process friend event: " + message.getPayload(), ex);
		}
	}
}
