package mono.employee;
import java.util.List;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/employee")
public class EmployeeController {
	private final EmployeeRepository repository;
	public EmployeeController(EmployeeRepository r) { this.repository = r; }
	@PostMapping("/") public Employee add(@RequestBody Employee e) { return repository.add(e); }
	@GetMapping("/{id}") public Employee findById(@PathVariable("id") Long id) { return repository.findById(id); }
	@GetMapping("/") public List<Employee> findAll() { return repository.findAll(); }
	@GetMapping("/department/{departmentId}") public List<Employee> findByDepartment(@PathVariable("departmentId") Long d) { return repository.findByDepartment(d); }
	@GetMapping("/organization/{organizationId}") public List<Employee> findByOrganization(@PathVariable("organizationId") Long o) { return repository.findByOrganization(o); }
}
