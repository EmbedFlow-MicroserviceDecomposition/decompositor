package io.quarkus.sample.superheroes.hero.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

import io.quarkus.sample.superheroes.hero.api.model.Hero;
import io.quarkus.sample.superheroes.hero.api.model.HeroPatch;
import java.net.URI;
/**
  * Hero API
  * <p>This API allows CRUD operations on a hero</p>
  */
@jakarta.ws.rs.Path("/api/heroes")
@jakarta.enterprise.context.ApplicationScoped
public interface HeroesResource {

     /**
     * Creates a valid hero
     *
     * @param hero 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Consumes({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> createHero(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid Hero hero
    );

     /**
     * Delete all heroes
     *
     */
    @jakarta.ws.rs.DELETE
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> deleteAllHeroes(
    );

     /**
     * Deletes an exiting hero
     *
     * @param id 
     */
    @jakarta.ws.rs.DELETE
    @jakarta.ws.rs.Path("/{id}")
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> deleteHero(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id
    );

     /**
     * Completely updates/replaces an exiting hero by replacing it with the passed-in hero
     *
     * @param id 
     * @param hero 
     */
    @jakarta.ws.rs.PUT
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Consumes({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> fullyUpdateHero(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id, 
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid Hero hero
    );

     /**
     * Returns all the heroes from the database
     *
     * @param nameFilter An optional filter parameter to filter results by name
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<List<Hero>> getAllHeroes(
        @jakarta.validation.Valid @jakarta.ws.rs.QueryParam("name_filter") String nameFilter
    );

     /**
     * Returns a hero for a given identifier
     *
     * @param id 
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> getHero(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id
    );

     /**
     * Returns a random hero
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/random")
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> getRandomHero(
    );

     /**
     * Partially updates an exiting hero
     *
     * @param id 
     * @param heroPatch 
     */
    @jakarta.ws.rs.PATCH
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> partiallyUpdateHero(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")Long id, 
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid HeroPatch heroPatch
    );

     /**
     * Completely replace all heroes with the passed-in heroes
     *
     * @param hero 
     */
    @jakarta.ws.rs.PUT
    @jakarta.ws.rs.Consumes({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> replaceAllHeroes(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid List<@Valid Hero> hero
    );

}
