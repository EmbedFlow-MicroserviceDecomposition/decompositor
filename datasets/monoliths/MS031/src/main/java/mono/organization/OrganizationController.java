package mono.organization;
import java.util.List;
import mono.department.*;
import mono.employee.*;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/organization")
public class OrganizationController {
	private final OrganizationRepository repository;
	private final DepartmentController departments;
	private final EmployeeRepository employeeRepository;
	public OrganizationController(OrganizationRepository r, DepartmentController d, EmployeeRepository e) { repository = r; departments = d; employeeRepository = e; }
	private static OrgEmployee oe(String n, Long id, int age, String pos) { OrgEmployee x = new OrgEmployee(); x.setId(id); x.setName(n); x.setAge(age); x.setPosition(pos); return x; }
	private static List<OrgDepartment> conv(List<Department> ds) {
		return ds.stream().map(d -> { OrgDepartment o = new OrgDepartment(); o.setId(d.getId()); o.setName(d.getName());
			o.setEmployees(d.getEmployees().stream().map(e -> oe(e.getName(), e.getId(), e.getAge(), e.getPosition())).toList()); return o; }).toList();
	}
	@PostMapping("/") public Organization add(@RequestBody Organization o) { return repository.add(o); }
	@GetMapping("/") public List<Organization> findAll() { return repository.findAll(); }
	@GetMapping("/{id}") public Organization findById(@PathVariable("id") Long id) { return repository.findById(id); }
	@GetMapping("/{id}/with-departments")
	public Organization findByIdWithDepartments(@PathVariable("id") Long id) {
		Organization o = repository.findById(id);
		o.setDepartments(conv(departments.findByOrganization(o.getId())));
		return o;
	}
	@GetMapping("/{id}/with-departments-and-employees")
	public Organization findByIdWithDepartmentsAndEmployees(@PathVariable("id") Long id) {
		Organization o = repository.findById(id);
		o.setDepartments(conv(departments.findByOrganizationWithEmployees(o.getId())));
		return o;
	}
	@GetMapping("/{id}/with-employees")
	public Organization findByIdWithEmployees(@PathVariable("id") Long id) {
		Organization o = repository.findById(id);
		o.setEmployees(employeeRepository.findByOrganization(o.getId()).stream().map(e -> oe(e.getName(), e.getId(), e.getAge(), e.getPosition())).toList());
		return o;
	}
}
