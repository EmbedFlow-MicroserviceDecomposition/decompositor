package tools.descartes.teastore.registryclient;

import java.util.ArrayList;
import java.util.List;

import tools.descartes.teastore.registry.rest.Registry;

/**
 * In-process replacement for the registry client. A module is "registered" once it has
 * finished starting, which the status page and the in-process operations observe.
 */
public final class RegistryClient {

  private static final RegistryClient CLIENT = new RegistryClient();

  private RegistryClient() {
  }

  public static RegistryClient getClient() {
    return CLIENT;
  }

  /**
   * Marks a module as available, under the host name its container had originally.
   * @param service module
   */
  public void register(Service service) {
    String name = service.getServiceName();
    String host = name.substring(name.lastIndexOf('.') + 1);
    Registry.getRegistryInstance().register(name, host + ":8080");
  }

  public boolean isAvailable(Service service) {
    return !Registry.getRegistryInstance().getLocations(service.getServiceName()).isEmpty();
  }

  /**
   * Locations of a module.
   * @param service module
   * @return list of servers
   */
  public List<Server> getServersForService(Service service) {
    List<Server> servers = new ArrayList<>();
    for (String location : Registry.getRegistryInstance().getLocations(service.getServiceName())) {
      servers.add(new Server(location));
    }
    return servers;
  }
}
