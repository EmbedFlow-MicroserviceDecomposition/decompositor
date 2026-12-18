package pl.piomin.monolith.account;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/api/accounts")
public class AccountApi {
    private final List<Account> accounts;
    public AccountApi() {
        accounts = new ArrayList<>();
        accounts.add(new Account(1, 1, "111111"));
        accounts.add(new Account(2, 2, "222222"));
        accounts.add(new Account(3, 3, "333333"));
        accounts.add(new Account(4, 4, "444444"));
        accounts.add(new Account(5, 1, "555555"));
        accounts.add(new Account(6, 2, "666666"));
        accounts.add(new Account(7, 2, "777777"));
    }
    @RequestMapping(method = RequestMethod.GET, value = "/number/{number}")
    public synchronized Account findByNumber(@PathVariable("number") String number) throws AccountNotFoundException {
        return accounts.stream().filter(it -> it.getNumber().equals(number)).findFirst()
                .orElseThrow(() -> new AccountNotFoundException("number : " + number));
    }
    @RequestMapping(method = RequestMethod.GET, value = "/customer/{customer}")
    public synchronized List<Account> findByCustomer(@PathVariable("customer") Integer customerId) {
        return accounts.stream().filter(it -> it.getCustomerId().intValue() == customerId.intValue()).collect(Collectors.toList());
    }
    @RequestMapping(method = RequestMethod.GET, value = "")
    public synchronized List<Account> findAll() { return accounts; }
    @RequestMapping(method = RequestMethod.GET, value = "/{id}")
    public synchronized Account findById(@PathVariable Integer id) throws AccountNotFoundException {
        return accounts.stream().filter(it -> it.getId().equals(id)).findFirst()
                .orElseThrow(() -> new AccountNotFoundException("id : " + id));
    }
    @RequestMapping(method = RequestMethod.POST, value = "")
    public synchronized Account createNewAccount(@RequestBody Account account) {
        if (account.getId() != null) return null;
        int size = accounts.size();
        account.setId(size + 1);
        accounts.add(account);
        return account;
    }
    @RequestMapping(method = RequestMethod.DELETE, value = "/{id}")
    public synchronized boolean deleteAccount(@PathVariable Integer id) {
        try { Account byId = findById(id); accounts.remove(byId); } catch (AccountNotFoundException e) { return false; }
        return true;
    }
}
