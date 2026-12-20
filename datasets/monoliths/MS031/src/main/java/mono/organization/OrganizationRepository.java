package mono.organization;
import java.util.*;
import org.springframework.stereotype.Repository;
@Repository
public class OrganizationRepository {
	private List<Organization> organizations = new ArrayList<>();
	{
		{ Organization x = new Organization(); x.setName("Microsoft"); x.setAddress("Redmond, Washington, USA"); add(x); }
		{ Organization x = new Organization(); x.setName("Oracle"); x.setAddress("Redwood City, California, USA"); add(x); }
	}
	public synchronized Organization add(Organization o) { o.setId((long) (organizations.size() + 1)); organizations.add(o); return o; }
	public synchronized Organization findById(Long id) { return organizations.stream().filter(a -> a.getId().equals(id)).findFirst().orElseThrow(); }
	public synchronized List<Organization> findAll() { return organizations; }
}
