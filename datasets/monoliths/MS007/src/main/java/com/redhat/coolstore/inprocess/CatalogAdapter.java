package com.redhat.coolstore.inprocess;

import java.util.List;
import java.util.stream.Collectors;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import com.redhat.coolstore.cart.CatalogClient;
import com.redhat.coolstore.cart.Product;
import com.redhat.coolstore.catalog.CatalogStore;

/** Cart to catalog call. Returns fresh copies, as deserialising an HTTP response did. */
@Component
public class CatalogAdapter implements CatalogClient {

    @Autowired
    private CatalogStore catalog;

    @Override
    public List<Product> products() {
        return catalog.getProducts().stream()
                .map(p -> new Product(p.getItemId(), p.getName(), p.getDesc(), p.getPrice()))
                .collect(Collectors.toList());
    }
}
