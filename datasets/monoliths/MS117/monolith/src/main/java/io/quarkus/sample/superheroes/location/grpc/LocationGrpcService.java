package io.quarkus.sample.superheroes.location.grpc;

import java.util.List;

import jakarta.enterprise.context.ApplicationScoped;

import io.quarkus.logging.Log;

import io.quarkus.sample.superheroes.location.mapping.LocationMapper;
import io.quarkus.sample.superheroes.location.service.LocationService;

/**
 * In-process facade of the locations service (ported from the Kotlin {@code LocationGrpcService} of grpc-locations).
 * <p>
 *   Each operation corresponds to an RPC of {@code locationservice-v1.proto}. Operations are blocking (as the
 *   {@code @Blocking} RPCs of the original); a gRPC {@code NOT_FOUND} status is represented by a {@code null} result.
 * </p>
 */
@ApplicationScoped
public class LocationGrpcService {
	private final LocationService locationService;

	public LocationGrpcService(LocationService locationService) {
		this.locationService = locationService;
	}

	public Location getRandomLocation() {
		Log.debug("Requesting a random location");
		return returnLocationOrNull(this.locationService.getRandomLocation());
	}

	public Location getLocationByName(String name) {
		Log.debugf("Getting location %s", name);
		return returnLocationOrNull(this.locationService.getLocationByName(name));
	}

	public void replaceAllLocations(List<Location> locations) {
		Log.debug("Replacing all locations");
		this.locationService.replaceAllLocations(locations.stream().map(LocationMapper::fromGrpcLocation).toList());
	}

	public List<Location> getAllLocations() {
		var allLocations = this.locationService.getAllLocations();
		Log.debugf("Got all locations: %s", allLocations);

		return allLocations.stream().map(LocationMapper::toGrpcLocation).toList();
	}

	public void deleteAllLocations() {
		Log.debug("Deleting all locations");
		this.locationService.deleteAllLocations();
	}

	public String hello() {
		Log.debug("Hello Location service");
		return "Hello Location Service";
	}

	private Location returnLocationOrNull(io.quarkus.sample.superheroes.location.Location location) {
		if (location != null) {
			Log.infof("Location found: %s", location);
			return LocationMapper.toGrpcLocation(location);
		}

		Log.info("No location was found");
		return null;
	}
}
