package mono.department;
import java.util.List;
import mono.employee.EmployeeRepository;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/department")
public class DepartmentController {
	private final DepartmentRepository repository;
	private final EmployeeRepository employeeRepository;
	public DepartmentController(DepartmentRepository r, EmployeeRepository er) { this.repository = r; this.employeeRepository = er; }
	@PostMapping("/") public Department add(@RequestBody Department d) { return repository.add(d); }
	@GetMapping("/{id}") public Department findById(@PathVariable("id") Long id) { return repository.findById(id); }
	@GetMapping("/") public List<Department> findAll() { return repository.findAll(); }
	@GetMapping("/organization/{organizationId}") public List<Department> findByOrganization(@PathVariable("organizationId") Long o) { return repository.findByOrganization(o); }
	@GetMapping("/organization/{organizationId}/with-employees")
	public List<Department> findByOrganizationWithEmployees(@PathVariable("organizationId") Long o) {
		List<Department> departments = repository.findByOrganization(o);
		departments.forEach(d -> d.setEmployees(employeeRepository.findByDepartment(d.getId()).stream().map(e -> {
			DeptEmployee x = new DeptEmployee(); x.setId(e.getId()); x.setName(e.getName()); x.setAge(e.getAge()); x.setPosition(e.getPosition()); return x;
		}).toList()));
		return departments;
	}
}
