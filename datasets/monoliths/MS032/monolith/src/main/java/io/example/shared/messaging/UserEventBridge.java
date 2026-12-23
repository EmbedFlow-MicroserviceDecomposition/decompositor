package io.example.shared.messaging;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.example.recommendation.domain.user.UserEvent;
import io.example.recommendation.domain.user.UserProcessor;
import org.springframework.messaging.Message;
import org.springframework.messaging.MessageHandler;
import org.springframework.messaging.support.MessageBuilder;
import org.springframework.stereotype.Component;
import reactor.util.Logger;
import reactor.util.Loggers;

/**
 * Replaces the Kafka {@code user} topic: converts user events emitted by the user module into the recommendation
 * module's {@link UserEvent} (as the JSON round trip through Kafka did) and hands them to {@link UserProcessor}.
 * Consumer failures are logged and never reach the producer, as with the broker.
 */
@Component
public class UserEventBridge implements MessageHandler {

	private final Logger logger = Loggers.getLogger(UserEventBridge.class);
	private final ObjectMapper objectMapper;
	private final UserProcessor userProcessor;

	public UserEventBridge(ObjectMapper objectMapper, UserProcessor userProcessor) {
		this.objectMapper = objectMapper;
		this.userProcessor = userProcessor;
	}

	@Override
	public void handleMessage(Message<?> message) {
		if (!(message.getPayload() instanceof io.example.user.domain.UserEvent)) {
			return;
		}
		try {
			UserEvent event = objectMapper.convertValue(message.getPayload(), UserEvent.class);
			userProcessor.apply(MessageBuilder.withPayload(event).copyHeaders(message.getHeaders()).build());
		} catch (Exception ex) {
			logger.error("Failed to process user event: " + message.getPayload(), ex);
		}
	}
}
