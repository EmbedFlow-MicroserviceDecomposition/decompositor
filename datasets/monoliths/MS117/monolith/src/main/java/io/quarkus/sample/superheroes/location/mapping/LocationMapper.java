package io.quarkus.sample.superheroes.location.mapping;

import io.quarkus.sample.superheroes.location.Location;
import io.quarkus.sample.superheroes.location.LocationType;

/**
 * Maps between the {@link Location} entity and the in-process {@link io.quarkus.sample.superheroes.location.grpc.Location} message
 * (ported from the Kotlin {@code LocationMapper} of grpc-locations).
 */
public final class LocationMapper {
	private LocationMapper() {
	}

	public static io.quarkus.sample.superheroes.location.grpc.Location toGrpcLocation(Location location) {
		return new io.quarkus.sample.superheroes.location.grpc.Location(
			location.getName(),
			(location.getDescription() != null) ? location.getDescription() : "",
			(location.getPicture() != null) ? location.getPicture() : "",
			location.getType()
		);
	}

	public static Location fromGrpcLocation(io.quarkus.sample.superheroes.location.grpc.Location location) {
		var l = new Location();
		l.setName(location.name());
		l.setDescription(location.description());
		l.setPicture(location.picture());
		l.setType((location.type() != null) ? location.type() : LocationType.OTHER);

		return l;
	}

	public static io.quarkus.sample.superheroes.location.grpc.Location toGrpcLocationMaybeNull(Location location) {
		return (location != null) ? toGrpcLocation(location) : null;
	}
}
