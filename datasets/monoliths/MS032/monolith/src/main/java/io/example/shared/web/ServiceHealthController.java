package io.example.shared.web;

import org.springframework.boot.actuate.health.HealthComponent;
import org.springframework.boot.actuate.health.HealthEndpoint;
import org.springframework.boot.actuate.health.HttpCodeStatusMapper;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Mono;
import reactor.core.scheduler.Schedulers;

import java.util.Map;

/**
 * Serves the health endpoints that were reachable through the gateway: {@code /actuator/health} (the gateway's own)
 * and {@code /<prefix>/actuator/health} (each service's). Each maps to a health group configured in
 * {@code application.yml} with the indicators the original service had.
 */
@RestController
public class ServiceHealthController {

	private static final MediaType ACTUATOR_V3 = MediaType.parseMediaType("application/vnd.spring-boot.actuator.v3+json");

	private final HealthEndpoint healthEndpoint;
	private final HttpCodeStatusMapper statusMapper;

	public ServiceHealthController(HealthEndpoint healthEndpoint, HttpCodeStatusMapper statusMapper) {
		this.healthEndpoint = healthEndpoint;
		this.statusMapper = statusMapper;
	}

	@GetMapping(path = "/actuator/health")
	public Mono<ResponseEntity<Map<String, Object>>> gatewayHealth() {
		return health("edge");
	}

	@GetMapping(path = "/{service:user|friend|recommendation}/actuator/health")
	public Mono<ResponseEntity<Map<String, Object>>> serviceHealth(@PathVariable String service) {
		return health(service);
	}

	private Mono<ResponseEntity<Map<String, Object>>> health(String group) {
		return Mono.fromCallable(() -> {
			HealthComponent health = healthEndpoint.healthForPath(group);
			return ResponseEntity.status(statusMapper.getStatusCode(health.getStatus()))
					.contentType(ACTUATOR_V3)
					.body(Map.<String, Object>of("status", health.getStatus().getCode()));
		}).subscribeOn(Schedulers.boundedElastic());
	}
}
