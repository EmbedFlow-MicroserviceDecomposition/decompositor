package io.quarkus.sample.superheroes.fight.client;

import java.time.temporal.ChronoUnit;

import jakarta.enterprise.context.ApplicationScoped;

import org.eclipse.microprofile.faulttolerance.CircuitBreaker;
import org.eclipse.microprofile.faulttolerance.Retry;

import io.quarkus.logging.Log;

import io.quarkus.sample.superheroes.fight.FightLocation;
import io.quarkus.sample.superheroes.fight.mapping.LocationMapper;
import io.quarkus.sample.superheroes.location.grpc.LocationGrpcService;

import io.opentelemetry.api.trace.SpanKind;
import io.opentelemetry.instrumentation.annotations.WithSpan;
import io.smallrye.faulttolerance.api.CircuitBreakerName;
import io.smallrye.mutiny.Uni;
import io.smallrye.mutiny.infrastructure.Infrastructure;

/**
 * Bean to be used for interacting with the Location service.
 * <p>
 *   In the monolith the Location service is called in-process instead of over gRPC. Its operations are blocking, so
 *   calls are run on a worker thread. A missing location (the original's gRPC {@code NOT_FOUND}) is {@code null}.
 * </p>
 */
@ApplicationScoped
public class LocationClient {
	private final LocationGrpcService locationService;
  private final LocationMapper locationMapper;

	public LocationClient(LocationGrpcService locationService, LocationMapper locationMapper) {
		this.locationService = locationService;
    this.locationMapper = locationMapper;
  }

	@CircuitBreaker(requestVolumeThreshold = 8, failureRatio = 0.5, delay = 2, delayUnit = ChronoUnit.SECONDS)
  @CircuitBreakerName("findRandomLocation")
  @Retry(maxRetries = 3, delay = 200, delayUnit = ChronoUnit.MILLIS)
  @WithSpan(kind = SpanKind.CLIENT, value = "LocationClient.findRandomLocation")
	public Uni<FightLocation> findRandomLocation() {
		Log.debug("Making request to location service to find a random location");

		return Uni.createFrom().item(this.locationService::getRandomLocation)
			.runSubscriptionOn(Infrastructure.getDefaultWorkerPool())
			.onItem().ifNotNull().transform(this.locationMapper::fromGrpc)
			.invoke(location -> Log.debugf("Got random location from locations service: %s", location));
	}

	@WithSpan(kind = SpanKind.CLIENT, value = "LocationClient.helloLocations")
	public Uni<String> helloLocations() {
		Log.debug("Making request to location service for hello operation");

		return Uni.createFrom().item(this.locationService::hello)
			.invoke(hello -> Log.debugf("Got response back from location service: %s", hello));
	}
}
