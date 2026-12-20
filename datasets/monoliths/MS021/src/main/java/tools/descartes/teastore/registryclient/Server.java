package tools.descartes.teastore.registryclient;

/**
 * Host and port of a (logical) service instance, as displayed on the status page.
 */
public final class Server {
  private final String host;
  private final int port;

  /**
   * Parses "host:port".
   * @param location location string
   */
  public Server(String location) {
    int colon = location.lastIndexOf(':');
    this.host = location.substring(0, colon);
    this.port = Integer.parseInt(location.substring(colon + 1));
  }

  public String getHost() {
    return host;
  }

  public int getPort() {
    return port;
  }

  @Override
  public String toString() {
    return host + ":" + port;
  }
}
