package com.ftgo.monolith;

import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

/** accounting service REST API. */
@RestController
@RequestMapping("/accounts")
public class AccountsController {
  @GetMapping("/{accountId}")
  public Map<String, Object> getAccount(@PathVariable String accountId) {
    Map<String, Object> r = new LinkedHashMap<>();
    r.put("accountId", accountId);
    return r;
  }
}
