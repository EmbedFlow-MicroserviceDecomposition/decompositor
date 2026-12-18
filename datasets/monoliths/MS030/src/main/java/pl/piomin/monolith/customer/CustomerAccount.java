package pl.piomin.monolith.customer;
import java.util.Objects;
public class CustomerAccount {
    private Integer id; private String number;
    public CustomerAccount() {}
    public CustomerAccount(Integer id, String number) { this.id = id; this.number = number; }
    public Integer getId() { return id; } public void setId(Integer id) { this.id = id; }
    public String getNumber() { return number; } public void setNumber(String n) { this.number = n; }
    @Override public boolean equals(Object o) { if (this == o) return true; if (!(o instanceof CustomerAccount)) return false; CustomerAccount a = (CustomerAccount) o;
        return Objects.equals(id, a.id) && Objects.equals(number, a.number); }
    @Override public int hashCode() { return Objects.hash(id, number); }
}
