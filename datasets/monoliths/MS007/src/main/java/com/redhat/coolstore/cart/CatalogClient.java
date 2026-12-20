package com.redhat.coolstore.cart;

import java.util.List;

/** The cart's view of the catalog; replaces the Feign client of the original cart service. */
public interface CatalogClient {
    List<Product> products();
}
