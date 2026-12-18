package com.ftgo.monolith;

import java.math.BigDecimal;
import java.util.Objects;

public class Money {
  public static final Money ZERO = new Money(0);
  private final BigDecimal amount;

  public Money(BigDecimal amount) { this.amount = amount; }
  public Money(String s) { this.amount = new BigDecimal(s); }
  public Money(int i) { this.amount = new BigDecimal(i); }

  public Money add(Money delta) { return new Money(amount.add(delta.amount)); }
  public boolean isGreaterThanOrEqual(Money other) { return amount.compareTo(other.amount) >= 0; }
  public String asString() { return amount.toPlainString(); }
  public Money multiply(int x) { return new Money(amount.multiply(new BigDecimal(x))); }

  @Override public boolean equals(Object o) {
    return o instanceof Money m && Objects.equals(amount, m.amount);
  }
  @Override public int hashCode() { return Objects.hash(amount); }
}
