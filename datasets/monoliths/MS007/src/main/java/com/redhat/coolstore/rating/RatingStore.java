package com.redhat.coolstore.rating;

import java.util.HashMap;
import java.util.Map;

import org.springframework.stereotype.Component;

/** Rating service: running averages per item, held in memory. Starts empty. */
@Component
public class RatingStore {

    private final Map<String, Rating> ratings = new HashMap<>();

    public synchronized Rating getRating(String itemId) {
        return ratings.get(itemId);
    }

    public synchronized Rating addRating(String itemId, double value) {
        Rating existing = ratings.get(itemId);
        Rating updated = existing == null
                ? new Rating(itemId, value, 1)
                : new Rating(itemId,
                        ((existing.getRating() * existing.getCount()) + value) / (existing.getCount() + 1),
                        existing.getCount() + 1);
        ratings.put(itemId, updated);
        return updated;
    }
}
