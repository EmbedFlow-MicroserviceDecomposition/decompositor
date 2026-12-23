package io.quarkus.sample.superheroes.fight.rest;

import jakarta.ws.rs.NotFoundException;
import jakarta.ws.rs.core.Context;
import jakarta.ws.rs.core.Response;
import jakarta.ws.rs.core.Response.Status;
import jakarta.ws.rs.core.UriInfo;
import jakarta.ws.rs.ext.ExceptionMapper;
import jakarta.ws.rs.ext.Provider;

/**
 * Turns a parameter conversion failure on the fights endpoints into a {@code 400}.
 * <p>
 *   In the monolith this mapper sees the requests of every service, so it only applies to {@code /api/fights}: the other
 *   services keep their default {@code 404}.
 * </p>
 */
@Provider
public class NotFoundExceptionMapper implements ExceptionMapper<NotFoundException> {
  @Context
  UriInfo uriInfo;

  @Override
  public Response toResponse(NotFoundException e) {
    return ((e.getCause() instanceof NumberFormatException) && isFightsRequest()) ?
           Response.fromResponse(e.getResponse()).status(Status.BAD_REQUEST).build() :
           e.getResponse();
  }

  private boolean isFightsRequest() {
    var path = this.uriInfo.getPath();
    return path.equals("/api/fights") || path.startsWith("/api/fights/");
  }
}
