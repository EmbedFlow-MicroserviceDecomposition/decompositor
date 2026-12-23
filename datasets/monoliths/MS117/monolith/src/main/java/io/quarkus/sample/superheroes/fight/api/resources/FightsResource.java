package io.quarkus.sample.superheroes.fight.api.resources;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;

import java.util.List;
import java.util.Map;

import io.quarkus.sample.superheroes.fight.api.model.Fight;
import io.quarkus.sample.superheroes.fight.api.model.FightImage;
import io.quarkus.sample.superheroes.fight.api.model.FightLocation;
import io.quarkus.sample.superheroes.fight.api.model.FightRequest;
import io.quarkus.sample.superheroes.fight.api.model.FightToNarrate;
import io.quarkus.sample.superheroes.fight.api.model.Fighters;
import io.quarkus.sample.superheroes.fight.api.model.ImageGenerationRequest;
/**
  * Fights API
  * <p>This API performs fights between a Hero and a Villain</p>
  */
@jakarta.ws.rs.Path("/api/fights")
@jakarta.enterprise.context.ApplicationScoped
public interface FightsResource {

     /**
     * Generate an image from a narration
     *
     * @param imageGenerationRequest 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Path("/narrate/image")
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<FightImage> generateImageFromNarration(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid ImageGenerationRequest imageGenerationRequest
    );

     /**
     * Returns fights (all rows, or a paginated page)
     *
     * When neither `page` nor `size` is supplied, the API returns every fight. When either `page` or `size` is supplied, results are paginated and ordered by fight date descending (newest first). Defaults are page 0 and size 20; `page` is clamped to at least 0, `size` to between 1 and 100. A page beyond available data returns HTTP 200 with an empty array. Non-integer `page` or `size` values return HTTP 400. 
     *
     * @param page Zero-based page index (pagination mode only). Negative values are clamped to 0. Non-integer values return 400.
     * @param size Page size (pagination mode only). Values are clamped to the range 1-100. Non-integer values return 400.
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<List<Fight>> getAllFights(
        @jakarta.validation.Valid @jakarta.ws.rs.QueryParam("page") Integer page, 
        @jakarta.validation.Valid @jakarta.ws.rs.QueryParam("size") Integer size
    );

     /**
     * Returns a fight for a given identifier
     *
     * @param id 
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/{id}")
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<jakarta.ws.rs.core.Response> getFight(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid @jakarta.ws.rs.PathParam("id")String id
    );

     /**
     * Returns random fighters
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/randomfighters")
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<Fighters> getRandomFighters(
    );

     /**
     * Returns a random location
     *
     */
    @jakarta.ws.rs.GET
    @jakarta.ws.rs.Path("/randomlocation")
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<FightLocation> getRandomLocation(
    );

     /**
     * Narrates a fight
     *
     * @param fightToNarrate 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Path("/narrate")
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"text/plain"})
    public io.smallrye.mutiny.Uni<String> narrateFight(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid FightToNarrate fightToNarrate
    );

     /**
     * Initiates a fight
     *
     * @param fightRequest 
     */
    @jakarta.ws.rs.POST
    @jakarta.ws.rs.Consumes({"application/json"})
    @jakarta.ws.rs.Produces({"application/json"})
    public io.smallrye.mutiny.Uni<Fight> performFight(
        @jakarta.validation.constraints.NotNull @jakarta.validation.Valid FightRequest fightRequest
    );

}
