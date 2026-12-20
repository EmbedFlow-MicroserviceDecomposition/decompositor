package com.redhat.coolstore.rating;

public class Rating {

    private final String itemId;
    private final double rating;
    private final long count;

    public Rating(String itemId, double rating, long count) {
        this.itemId = itemId;
        this.rating = rating;
        this.count = count;
    }

    public String getItemId() {
        return itemId;
    }

    public double getRating() {
        return rating;
    }

    public long getCount() {
        return count;
    }
}
