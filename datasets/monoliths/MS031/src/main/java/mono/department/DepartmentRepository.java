package mono.department;
import java.util.*;
import org.springframework.stereotype.Repository;
@Repository
public class DepartmentRepository {
	private List<Department> departments = new ArrayList<>();
	{
		{ Department x = new Department(); x.setOrganizationId(1L); x.setName("Development"); add(x); }
		{ Department x = new Department(); x.setOrganizationId(1L); x.setName("Operations"); add(x); }
		{ Department x = new Department(); x.setOrganizationId(2L); x.setName("Development"); add(x); }
		{ Department x = new Department(); x.setOrganizationId(2L); x.setName("Operations"); add(x); }
	}
	public synchronized Department add(Department d) { d.setId((long) (departments.size() + 1)); departments.add(d); return d; }
	public synchronized Department findById(Long id) { return departments.stream().filter(a -> a.getId().equals(id)).findFirst().orElseThrow(); }
	public synchronized List<Department> findAll() { return departments; }
	public synchronized List<Department> findByOrganization(Long o) { return departments.stream().filter(a -> a.getOrganizationId().equals(o)).toList(); }
}
