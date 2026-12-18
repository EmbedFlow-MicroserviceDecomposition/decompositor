package mono.employee;
public class Employee {
	private Long id; private Long organizationId; private Long departmentId; private String name; private int age; private String position;
	public Employee() {}
	public Employee(Long organizationId, Long departmentId, String name, int age, String position) { this.organizationId = organizationId; this.departmentId = departmentId; this.name = name; this.age = age; this.position = position; }
	public Long getId() { return id; } public void setId(Long v) { id = v; }
	public Long getOrganizationId() { return organizationId; } public void setOrganizationId(Long v) { organizationId = v; }
	public Long getDepartmentId() { return departmentId; } public void setDepartmentId(Long v) { departmentId = v; }
	public String getName() { return name; } public void setName(String v) { name = v; }
	public int getAge() { return age; } public void setAge(int v) { age = v; }
	public String getPosition() { return position; } public void setPosition(String v) { position = v; }
}
