package io.quarkus.sample.superheroes.location.grpc;

import io.quarkus.sample.superheroes.location.LocationType;

/**
 * In-process replacement of the {@code Location} protobuf message from {@code locationservice-v1.proto}.
 * As with protobuf, string fields are never {@code null} (they default to an empty string).
 */
public record Location(String name, String description, String picture, LocationType type) {
}
