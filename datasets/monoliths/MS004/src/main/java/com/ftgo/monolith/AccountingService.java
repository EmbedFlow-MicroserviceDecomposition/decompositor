package com.ftgo.monolith;

import org.springframework.stereotype.Service;

import java.util.HashSet;
import java.util.Set;

/** accounting service domain (accounts are created when a consumer is created). */
@Service
public class AccountingService {
  private final Set<String> accounts = new HashSet<>();

  public void create(String accountId) {
    accounts.add(accountId);
  }

  /** authorize / reverse / revise all just require that the account exists. */
  public void requireAccount(long consumerId) {
    if (!accounts.contains(Long.toString(consumerId))) throw new IllegalStateException("account not found");
  }
}
