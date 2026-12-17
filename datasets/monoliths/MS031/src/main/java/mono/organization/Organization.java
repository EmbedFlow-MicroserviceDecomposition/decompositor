package mono.organization;
import java.util.*;
public class Organization {
	private Long id; private String name; private String address;
	private List<OrgDepartment> departments = new ArrayList<>(); private List<OrgEmployee> employees = new ArrayList<>();
	public Organization() {}
	public Organization(String name, String address) { this.name = name; this.address = address; }
	public Long getId() { return id; } public void setId(Long v) { id = v; }
	public String getName() { return name; } public void setName(String v) { name = v; }
	public String getAddress() { return address; } public void setAddress(String v) { address = v; }
	public List<OrgDepartment> getDepartments() { return departments; } public void setDepartments(List<OrgDepartment> v) { departments = v; }
	public List<OrgEmployee> getEmployees() { return employees; } public void setEmployees(List<OrgEmployee> v) { employees = v; }
}
