package mono.department;
public class DeptEmployee {
	private Long id; private String name; private int age; private String position;
	public DeptEmployee() {}
	public DeptEmployee(String name, int age, String position) { this.name = name; this.age = age; this.position = position; }
	public Long getId() { return id; } public void setId(Long v) { id = v; }
	public String getName() { return name; } public void setName(String v) { name = v; }
	public int getAge() { return age; } public void setAge(int v) { age = v; }
	public String getPosition() { return position; } public void setPosition(String v) { position = v; }
}
