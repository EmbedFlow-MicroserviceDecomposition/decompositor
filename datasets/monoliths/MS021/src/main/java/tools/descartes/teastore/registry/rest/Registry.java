package tools.descartes.teastore.registry.rest;

import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;

/**
 * Registry for the modules (derived from the registry service, without heartbeats).
 *
 * @author Simon Eismann
 */
public final class Registry {

  private static final Registry REGISTRY = new Registry();
  private final Map<String, List<String>> serviceLocationMap = new ConcurrentHashMap<>();

  private Registry() {
  }

  public static Registry getRegistryInstance() {
    return REGISTRY;
  }

  /**
   * Returns all locations for a service.
   * @param name name of the service
   * @return list over all locations
   */
  public List<String> getLocations(String name) {
    return serviceLocationMap.computeIfAbsent(name, k -> new CopyOnWriteArrayList<>());
  }

  /**
   * Registers a service instance.
   * @param name name of the service
   * @param location instance location
   * @return false if already registered
   */
  public synchronized boolean register(String name, String location) {
    List<String> locations = getLocations(name);
    if (locations.contains(location)) {
      return false;
    }
    return locations.add(location);
  }
}
