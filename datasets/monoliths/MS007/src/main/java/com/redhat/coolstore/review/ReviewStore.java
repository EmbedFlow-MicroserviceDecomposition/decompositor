package com.redhat.coolstore.review;

import java.util.ArrayList;
import java.util.Date;
import java.util.List;

import org.springframework.stereotype.Component;

/** Review service: the rows of its Flyway data script, held in memory. */
@Component
public class ReviewStore {

    private final List<Review> reviews = new ArrayList<>();

    public ReviewStore() {
        add(1, "329299", "James Falkner", 1449273600000L, "Best hate EVAR", 5, "This is the best hat I've ever worn!!");
        add(2, "329299", "Vijay Singh", 1449360000000L, "Meh.. I've seen better", 2, "Meh.. I've seen better");
        add(3, "165613", "Susan Ellington", 1512604800000L, "Awesome A++", 5, "Great gift for dad for the holidays. Super clean.");
        add(4, "165614", "Manikrao Singham", 1481155200000L, "Needs of my son", 3, "My son needs one of these");
        add(5, "165954", "Ce Lam", 1481241600000L, "Never buy", 5, "I will never buy a different type of this item");
        add(6, "444434", "Harold Washington", 1418169600000L, "Broken dreams", 1, "Nope. Broke on the first try, and this store won't return it");
        add(7, "444435", "Tony Stark", 1386720000000L, "World saver", 5, "Really helps when saving the world. Would buy again.");
        add(8, "444436", "King Kong", 1355270400000L, "Me no like", 5, "I can't honestly recommend this to my simian bretheran. It does not deal well with lots of hair or my penchant for constant roaring");
    }

    private void add(int id, String itemId, String user, long date, String title, int rating, String content) {
        reviews.add(new Review(id, itemId, rating, content, user, title, new Date(date)));
    }

    public List<Review> getReviews(String itemId) {
        List<Review> result = new ArrayList<>();
        for (Review review : reviews) {
            if (review.getItemId().equals(itemId)) {
                result.add(review);
            }
        }
        return result;
    }
}
