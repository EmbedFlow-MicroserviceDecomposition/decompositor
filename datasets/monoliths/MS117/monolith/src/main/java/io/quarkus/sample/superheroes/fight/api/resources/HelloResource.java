package io.quarkus.sample.superheroes.fight.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

/**
  * Fights API
  * <p>This API performs fights between a Hero and a Villain</p>
  */
@jakarta.ws.rs.Path("/api/fights/hello")
@jakarta.enterprise.context.ApplicationScoped
public interface HelloResource {

     /**
     * Ping hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> hello(
    );

     /**
     * Ping Heroes hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/heroes")
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> helloHeroes(
    );

     /**
     * Ping Locations hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/locations")
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> helloLocations(
    );

     /**
     * Ping Narration hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/narration")
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> helloNarration(
    );

     /**
     * Ping Villains hello
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/villains")
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> helloVillains(
    );

}
