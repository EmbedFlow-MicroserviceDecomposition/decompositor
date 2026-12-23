package io.example.friend.domain.user;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.example.user.domain.UserService;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

/**
 * Looks up users owned by the user module. The REST call to the user service has been replaced by an in-process
 * call to {@link UserService}; the result is mapped onto this module's {@link User} projection the same way the
 * JSON response was deserialized before.
 */
@Service
public class UserClient {

	private final UserService userService;
	private final ObjectMapper objectMapper;

	public UserClient(UserService userService, ObjectMapper objectMapper) {
		this.userService = userService;
		this.objectMapper = objectMapper;
	}

	public Mono<User> getUser(Long userId) {

		Mono<User> user;

		try {
			user = userService.find(userId)
					.map(u -> objectMapper.convertValue(u, User.class))
					.single()
					.log();
		} catch (Exception ex) {
			throw new RuntimeException("Could not retrieve user", ex);
		}

		return user;
	}
}
