package io.example.recommendation;


import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.neo4j.repository.config.EnableNeo4jRepositories;

/**
 * This event stream processor monitors a stream of events from multiple microservices and builds an eventually
 * consistent view of all domain data as a graph in Neo4j.
 *
 * In the monolith this is the configuration of the recommendation module; events arrive in-process.
 *
 * @author Kenny Bastani
 */
@Configuration
@EnableNeo4jRepositories(value = {"io.example.recommendation.domain.user"},
        transactionManagerRef = "neo4jTransactionManager")
@EntityScan({"io.example.recommendation.domain.user.entity"})
public class RecommendationService {
}
