package io.quarkus.sample.superheroes.location.service;

import java.util.Collection;
import java.util.List;

import jakarta.enterprise.context.ApplicationScoped;
import jakarta.transaction.Transactional;

import io.quarkus.sample.superheroes.location.Location;
import io.quarkus.sample.superheroes.location.repository.LocationRepository;

import io.opentelemetry.instrumentation.annotations.SpanAttribute;
import io.opentelemetry.instrumentation.annotations.WithSpan;

/**
 * Business logic for locations (ported from the Kotlin {@code LocationService} of grpc-locations).
 */
@ApplicationScoped
public class LocationService {
	private final LocationRepository locationRepository;

	public LocationService(LocationRepository locationRepository) {
		this.locationRepository = locationRepository;
	}

	@WithSpan("LocationService.getRandomLocation")
	public Location getRandomLocation() {
		return this.locationRepository.findRandom();
	}

	@WithSpan("LocationService.getAllLocations")
	public List<Location> getAllLocations() {
		return this.locationRepository.listAll();
	}

	@WithSpan("LocationService.getLocationByName")
	public Location getLocationByName(@SpanAttribute("arg.name") String name) {
		return (name != null) ? this.locationRepository.findByName(name) : null;
	}

	@WithSpan("LocationService.deleteAllLocations")
	@Transactional
	public void deleteAllLocations() {
		this.locationRepository.deleteAll();
	}

	@WithSpan("LocationService.replaceAllLocations")
	@Transactional
	public void replaceAllLocations(Collection<Location> locations) {
		this.locationRepository.deleteAll();

		if (!locations.isEmpty()) {
			this.locationRepository.persist(locations);
		}
	}
}
