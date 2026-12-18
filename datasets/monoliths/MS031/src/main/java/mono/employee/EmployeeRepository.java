package mono.employee;
import java.util.*;
import org.springframework.stereotype.Repository;
@Repository
public class EmployeeRepository {
	private List<Employee> employees = new ArrayList<>();
	{
		{ Employee x = new Employee(); x.setOrganizationId(1L); x.setDepartmentId(1L); x.setName("John Smith"); x.setAge(34); x.setPosition("Analyst"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(1L); x.setDepartmentId(1L); x.setName("Darren Hamilton"); x.setAge(37); x.setPosition("Manager"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(1L); x.setDepartmentId(1L); x.setName("Tom Scott"); x.setAge(26); x.setPosition("Developer"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(1L); x.setDepartmentId(2L); x.setName("Anna London"); x.setAge(39); x.setPosition("Analyst"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(1L); x.setDepartmentId(2L); x.setName("Patrick Dempsey"); x.setAge(27); x.setPosition("Developer"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(2L); x.setDepartmentId(3L); x.setName("Kevin Price"); x.setAge(38); x.setPosition("Developer"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(2L); x.setDepartmentId(3L); x.setName("Ian Scott"); x.setAge(34); x.setPosition("Developer"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(2L); x.setDepartmentId(3L); x.setName("Andrew Campton"); x.setAge(30); x.setPosition("Manager"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(2L); x.setDepartmentId(4L); x.setName("Steve Franklin"); x.setAge(25); x.setPosition("Developer"); add(x); }
		{ Employee x = new Employee(); x.setOrganizationId(2L); x.setDepartmentId(4L); x.setName("Elisabeth Smith"); x.setAge(30); x.setPosition("Developer"); add(x); }
	}
	public synchronized Employee add(Employee e) { e.setId((long) (employees.size() + 1)); employees.add(e); return e; }
	public synchronized Employee findById(Long id) { return employees.stream().filter(a -> a.getId().equals(id)).findFirst().orElseThrow(); }
	public synchronized List<Employee> findAll() { return employees; }
	public synchronized List<Employee> findByDepartment(Long d) { return employees.stream().filter(a -> a.getDepartmentId().equals(d)).toList(); }
	public synchronized List<Employee> findByOrganization(Long o) { return employees.stream().filter(a -> a.getOrganizationId().equals(o)).toList(); }
}
