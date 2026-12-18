package mono.department;
import java.util.*;
public class Department {
	private Long id; private Long organizationId; private String name; private List<DeptEmployee> employees = new ArrayList<>();
	public Department() {}
	public Department(Long organizationId, String name) { this.organizationId = organizationId; this.name = name; }
	public Long getId() { return id; } public void setId(Long v) { id = v; }
	public Long getOrganizationId() { return organizationId; } public void setOrganizationId(Long v) { organizationId = v; }
	public String getName() { return name; } public void setName(String v) { name = v; }
	public List<DeptEmployee> getEmployees() { return employees; } public void setEmployees(List<DeptEmployee> v) { employees = v; }
}
