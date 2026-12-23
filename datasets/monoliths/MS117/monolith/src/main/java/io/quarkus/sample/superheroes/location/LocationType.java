package io.quarkus.sample.superheroes.location;

/**
 * Type of a {@link Location} (ported from the Kotlin {@code LocationType} enum of grpc-locations).
 * <p>
 *   The original converted to and from the protobuf enum; in-process the enum itself is used, {@code OTHER}
 *   standing for the unrecognized protobuf value.
 * </p>
 */
public enum LocationType {
	PLANET,
	CITY,
	PLACE,
	ISLAND,
	COUNTRY,
	MOON,
	OTHER
}
