package pl.piomin.monolith.customer;
import java.util.List;
import java.util.stream.Collectors;
import org.springframework.stereotype.Component;
import pl.piomin.monolith.account.AccountApi;
/** In-process replacement for the Feign client. */
@Component
public class AccountClient {
    private final AccountApi accountApi;
    public AccountClient(AccountApi accountApi) { this.accountApi = accountApi; }
    public List<CustomerAccount> getAccounts(Integer customerId) {
        return accountApi.findByCustomer(customerId).stream()
                .map(a -> new CustomerAccount(a.getId(), a.getNumber())).collect(Collectors.toList());
    }
}
