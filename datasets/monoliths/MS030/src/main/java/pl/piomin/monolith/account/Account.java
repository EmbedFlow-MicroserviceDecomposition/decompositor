package pl.piomin.monolith.account;
import java.util.Objects;
public class Account {
    private Integer id; private Integer customerId; private String number;
    public Account() {}
    public Account(Integer id, Integer customerId, String number) { this.id = id; this.customerId = customerId; this.number = number; }
    public Integer getId() { return id; } public void setId(Integer id) { this.id = id; }
    public Integer getCustomerId() { return customerId; } public void setCustomerId(Integer c) { this.customerId = c; }
    public String getNumber() { return number; } public void setNumber(String n) { this.number = n; }
    @Override public boolean equals(Object o) { if (this == o) return true; if (!(o instanceof Account)) return false; Account a = (Account) o;
        return Objects.equals(id, a.id) && Objects.equals(customerId, a.customerId) && Objects.equals(number, a.number); }
    @Override public int hashCode() { return Objects.hash(id, customerId, number); }
}
