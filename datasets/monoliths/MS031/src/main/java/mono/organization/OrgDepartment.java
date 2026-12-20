package mono.organization;
import java.util.*;
public class OrgDepartment {
	private Long id; private String name; private List<OrgEmployee> employees = new ArrayList<>();
	public OrgDepartment() {}
	public OrgDepartment(String name) { this.name = name; }
	public Long getId() { return id; } public void setId(Long v) { id = v; }
	public String getName() { return name; } public void setName(String v) { name = v; }
	public List<OrgEmployee> getEmployees() { return employees; } public void setEmployees(List<OrgEmployee> v) { employees = v; }
}
