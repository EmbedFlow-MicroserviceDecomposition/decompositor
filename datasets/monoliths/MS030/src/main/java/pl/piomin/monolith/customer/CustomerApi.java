package pl.piomin.monolith.customer;
import java.util.ArrayList;
import java.util.List;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/api/customers")
public class CustomerApi {
    private final AccountClient accountClient;
    private final List<Customer> customers;
    public CustomerApi(AccountClient accountClient) {
        this.accountClient = accountClient;
        customers = new ArrayList<>();
        customers.add(new Customer(1, "12345", "Adam Kowalski", CustomerType.INDIVIDUAL));
        customers.add(new Customer(2, "12346", "Anna Malinowska", CustomerType.INDIVIDUAL));
        customers.add(new Customer(3, "12347", "Pawe\u0142 Michalski", CustomerType.INDIVIDUAL));
        customers.add(new Customer(4, "12348", "Karolina Lewandowska", CustomerType.INDIVIDUAL));
    }
    @RequestMapping(method = RequestMethod.GET, value = "/pesel/{pesel}")
    public synchronized Customer findByPesel(@PathVariable("pesel") String pesel) throws CustomerNotFoundException {
        return customers.stream().filter(it -> it.getPesel().equals(pesel)).findFirst()
                .orElseThrow(() -> new CustomerNotFoundException("pesel : " + pesel));
    }
    @RequestMapping(method = RequestMethod.GET, value = "")
    public synchronized List<Customer> findAll() { return customers; }
    @RequestMapping(method = RequestMethod.GET, value = "/{id}")
    public synchronized Customer findById(@PathVariable("id") Integer id) throws CustomerNotFoundException {
        Customer customer = customers.stream().filter(it -> it.getId().intValue() == id.intValue())
                .findFirst().orElseThrow(() -> new CustomerNotFoundException("id : " + id));
        customer.setAccounts(accountClient.getAccounts(id));
        return customer;
    }
    @RequestMapping(method = RequestMethod.POST, value = "")
    public synchronized Customer createNewCustomer(@RequestBody Customer customer) {
        if (customer.getId() != null) return null;
        int size = customers.size();
        customer.setId(size + 1);
        customers.add(customer);
        return customer;
    }
    @RequestMapping(method = RequestMethod.DELETE, value = "/{id}")
    public synchronized boolean deleteCustomer(@PathVariable Integer id) {
        try { Customer byId = findById(id); customers.remove(byId); } catch (CustomerNotFoundException e) { return false; }
        return true;
    }
}
