package io.quarkus.sample.superheroes.location.repository;

import java.util.Random;

import jakarta.enterprise.context.ApplicationScoped;

import io.quarkus.hibernate.orm.panache.PanacheRepository;

import io.quarkus.sample.superheroes.location.Location;

/**
 * Repository for {@link Location}s (ported from the Kotlin {@code LocationRepository} of grpc-locations).
 */
@ApplicationScoped
public class LocationRepository implements PanacheRepository<Location> {
	private final Random random = new Random();

	public Location findRandom() {
		var countLocations = count();

		if (countLocations > 0) {
			var randomLocation = this.random.nextInt((int) countLocations);
			return findAll().page(randomLocation, 1).firstResult();
		}

		return null;
	}

	public Location findByName(String name) {
		return find("name", name).firstResult();
	}
}
