package com.redhat.coolstore.inventory;

import java.util.HashMap;
import java.util.Map;

import org.springframework.stereotype.Component;

/** Inventory service: the rows of its import.sql, held in memory. */
@Component
public class InventoryStore {

    private final Map<String, Inventory> rows = new HashMap<>();

    public InventoryStore() {
        add("329299", 35, "Raleigh");
        add("329199", 12, "Raleigh");
        add("165613", 45, "Raleigh");
        add("165954", 87, "Raleigh");
        add("444434", 43, "Raleigh");
        add("444435", 32, "Raleigh");
        add("444436", 53, "Tokyo");
    }

    private void add(String itemId, int quantity, String location) {
        rows.put(itemId, new Inventory(itemId, quantity, location, "http://maps.google.com/?q=" + location));
    }

    public Inventory getInventory(String itemId) {
        return rows.get(itemId);
    }
}
