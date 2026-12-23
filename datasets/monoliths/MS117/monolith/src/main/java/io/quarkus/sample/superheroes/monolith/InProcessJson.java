package io.quarkus.sample.superheroes.monolith;

import jakarta.enterprise.context.ApplicationScoped;

import com.fasterxml.jackson.databind.ObjectMapper;

/**
 * Converts an object of one service into the type another service expects, exactly as if it had been written to JSON
 * by the first service and read back by the second. Replaces the JSON (de)serialization of the former HTTP calls
 * between services, so that the same fields are kept, renamed or dropped (for example empty strings, which the
 * services do not serialize).
 */
@ApplicationScoped
public class InProcessJson {
  private final ObjectMapper objectMapper;

  public InProcessJson(ObjectMapper objectMapper) {
    this.objectMapper = objectMapper;
  }

  public <T> T convert(Object value, Class<T> targetType) {
    return (value != null) ? this.objectMapper.convertValue(value, targetType) : null;
  }
}
