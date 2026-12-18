package pl.piomin.monolith.customer;
import java.util.List;
import java.util.Objects;
public class Customer {
    private Integer id; private String pesel; private String name; private CustomerType type; private List<CustomerAccount> accounts;
    public Customer() {}
    public Customer(int id, String pesel, String name, CustomerType type) { this.id = id; this.pesel = pesel; this.name = name; this.type = type; }
    public Integer getId() { return id; } public void setId(Integer id) { this.id = id; }
    public String getPesel() { return pesel; } public void setPesel(String p) { this.pesel = p; }
    public String getName() { return name; } public void setName(String n) { this.name = n; }
    public CustomerType getType() { return type; } public void setType(CustomerType t) { this.type = t; }
    public List<CustomerAccount> getAccounts() { return accounts; } public void setAccounts(List<CustomerAccount> a) { this.accounts = a; }
    @Override public boolean equals(Object o) { if (this == o) return true; if (!(o instanceof Customer)) return false; Customer c = (Customer) o;
        return Objects.equals(id, c.id) && Objects.equals(pesel, c.pesel) && Objects.equals(name, c.name) && type == c.type && Objects.equals(accounts, c.accounts); }
    @Override public int hashCode() { return Objects.hash(id, pesel, name, type, accounts); }
}
