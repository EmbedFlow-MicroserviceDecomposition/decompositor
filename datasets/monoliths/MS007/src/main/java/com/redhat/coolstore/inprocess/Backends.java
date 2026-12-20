package com.redhat.coolstore.inprocess;

import java.io.ByteArrayOutputStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.List;

import org.apache.camel.Exchange;
import org.apache.camel.Message;
import org.apache.camel.Processor;
import org.apache.camel.converter.stream.InputStreamCache;
import org.apache.camel.util.UnsafeUriCharactersEncoder;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.redhat.coolstore.cart.ShoppingCartService;
import com.redhat.coolstore.catalog.CatalogStore;
import com.redhat.coolstore.inventory.Inventory;
import com.redhat.coolstore.inventory.InventoryStore;
import com.redhat.coolstore.rating.Rating;
import com.redhat.coolstore.rating.RatingStore;
import com.redhat.coolstore.review.ReviewStore;

/**
 * Stands where the gateway's HTTP client was. It reads the same CamelHttpUri the
 * gateway used to request, resolves it the way the receiving service did, and
 * leaves the message as an HTTP response would have: status, headers and body.
 * Any non-2xx outcome is thrown, so that the Hystrix fallbacks still apply.
 */
@Component
public class Backends implements Processor {

    private final ObjectMapper mapper = new ObjectMapper();

    @Autowired
    private ShoppingCartService carts;
    @Autowired
    private CatalogStore catalog;
    @Autowired
    private InventoryStore inventory;
    @Autowired
    private RatingStore ratings;
    @Autowired
    private ReviewStore reviews;

    @Override
    public void process(Exchange exchange) throws Exception {
        Message message = exchange.getIn();
        // the HTTP client consumed this header, so it is not echoed after a call that succeeds
        message.removeHeader("User-Agent");

        Object methodHeader = message.getHeader(Exchange.HTTP_METHOD);
        String method = methodHeader == null ? "GET" : methodHeader.toString();
        URI uri = new URI(UnsafeUriCharactersEncoder.encodeHttpURI(message.getHeader(Exchange.HTTP_URI, String.class)));

        switch (uri.getHost()) {
            case "catalog":
                requireJsonAccepted(message);
                reply(message, 200, catalog.getProducts());
                break;
            case "inventory":
                requireJsonAccepted(message);
                List<String> path = segments(uri, true);
                check(path.size() == 3, 404);
                Inventory found = inventory.getInventory(decode(path.get(2)));
                reply(message, found == null ? 204 : 200, found);
                break;
            case "cart":
                cart(message, method, uri);
                break;
            case "rating":
                rating(message, method, segments(uri, false));
                break;
            case "review":
                List<String> review = segments(uri, true);
                check(review.size() == 3 && "review".equals(review.get(1)), 404);
                requireJsonAccepted(message);
                reply(message, 200, reviews.getReviews(decode(review.get(2))));
                break;
            default:
                throw new IllegalStateException("Unknown service " + uri.getHost());
        }
    }

    private void cart(Message message, String method, URI uri) throws Exception {
        String raw = uri.getRawPath().toLowerCase();
        // the servlet container of the cart service rejected these outright
        check(!raw.contains("%2f") && !raw.contains("%5c") && !raw.contains("%00"), 400);
        List<String> path = segments(uri, true);
        check(path.size() >= 3 && "cart".equals(path.get(1)), 404);
        List<String> args = path.subList(2, path.size());
        requireJsonAccepted(message);

        Object result;
        if ("GET".equals(method) && args.size() == 1) {
            result = carts.getShoppingCart(decode(args.get(0)));
        } else if ("POST".equals(method) && args.size() == 2 && "checkout".equals(args.get(0))) {
            result = carts.checkout(decode(args.get(1)));
        } else if ("POST".equals(method) && args.size() == 2) {
            result = carts.set(decode(args.get(0)), decode(args.get(1)));
        } else if ("POST".equals(method) && args.size() == 3) {
            result = carts.addItem(decode(args.get(0)), decode(args.get(1)), quantity(args.get(2)));
        } else if ("DELETE".equals(method) && args.size() == 3) {
            result = carts.deleteItem(decode(args.get(0)), decode(args.get(1)), quantity(args.get(2)));
        } else {
            throw new BackendException(404);
        }
        reply(message, 200, result);
        message.setHeader("X-Application-Context", "cart-service");
    }

    private void rating(Message message, String method, List<String> path) throws Exception {
        check(path.size() >= 3 && "rating".equals(path.get(1)), 404);
        if ("POST".equals(method) && path.size() == 4) {
            double value = Double.parseDouble(decode(path.get(3)));
            reply(message, 201, ratings.addRating(decode(path.get(2)), value));
        } else if ("GET".equals(method) && path.size() == 3) {
            Rating found = ratings.getRating(decode(path.get(2)));
            check(found != null, 404);
            reply(message, 200, found);
        } else {
            throw new BackendException(404);
        }
    }

    private static int quantity(String segment) {
        try {
            return Integer.parseInt(decode(segment));
        } catch (NumberFormatException e) {
            throw new BackendException(404);
        }
    }

    /** Path segments after the leading slash, without one trailing slash; empty ones do not match. */
    private static List<String> segments(URI uri, boolean stripMatrixParameters) {
        List<String> result = new ArrayList<>(Arrays.asList(uri.getRawPath().substring(1).split("/", -1)));
        for (int i = 0; stripMatrixParameters && i < result.size(); i++) {
            int semicolon = result.get(i).indexOf(';');
            if (semicolon >= 0) {
                result.set(i, result.get(i).substring(0, semicolon));
            }
        }
        if (result.get(result.size() - 1).isEmpty()) {
            result.remove(result.size() - 1);
        }
        for (String segment : result) {
            check(!segment.isEmpty(), 404);
        }
        return result;
    }

    private static String decode(String segment) {
        StringBuilder out = new StringBuilder();
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        for (int i = 0; i < segment.length(); i++) {
            char c = segment.charAt(i);
            if (c == '%' && i + 2 < segment.length()) {
                bytes.write(Integer.parseInt(segment.substring(i + 1, i + 3), 16));
                i += 2;
            } else {
                flush(out, bytes);
                out.append(c);
            }
        }
        flush(out, bytes);
        return out.toString();
    }

    private static void flush(StringBuilder out, ByteArrayOutputStream bytes) {
        if (bytes.size() > 0) {
            out.append(new String(bytes.toByteArray(), StandardCharsets.UTF_8));
            bytes.reset();
        }
    }

    /** Content negotiation of the JAX-RS services, which only produce application/json. */
    private static void requireJsonAccepted(Message message) {
        Object header = message.getHeader("Accept");
        if (header == null) {
            return;
        }
        String accept = header instanceof Collection
                ? String.join(",", ((Collection<?>) header).stream().map(String::valueOf).toArray(String[]::new))
                : header.toString();
        if (accept.trim().isEmpty()) {
            return;
        }
        for (MediaType type : MediaType.parseMediaTypes(accept)) {
            if (type.isWildcardType() || ("application".equalsIgnoreCase(type.getType())
                    && ("*".equals(type.getSubtype()) || "json".equalsIgnoreCase(type.getSubtype())))) {
                return;
            }
        }
        throw new BackendException(406);
    }

    private void reply(Message message, int status, Object body) throws Exception {
        message.setHeader(Exchange.HTTP_RESPONSE_CODE, status);
        if (body == null) {
            message.removeHeader("Content-Type");
            message.setBody(null);
        } else {
            message.setHeader("Content-Type", "application/json");
            message.setBody(new InputStreamCache(mapper.writeValueAsBytes(body)));
        }
    }

    private static void check(boolean condition, int status) {
        if (!condition) {
            throw new BackendException(status);
        }
    }

    private static class BackendException extends RuntimeException {
        private static final long serialVersionUID = 1L;

        BackendException(int status) {
            super("Backend call failed with status " + status);
        }
    }
}
