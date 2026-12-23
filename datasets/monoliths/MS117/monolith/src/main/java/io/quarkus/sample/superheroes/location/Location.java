package io.quarkus.sample.superheroes.location;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

/**
 * JPA entity class for a Location (ported from the Kotlin {@code Location} class of grpc-locations).
 */
@Entity
@Table(name = "locations")
public class Location {
	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@NotNull
	@Size(min = 3, max = 50)
	@Column(nullable = false, length = 50, unique = true)
	private String name;

	@Column(columnDefinition = "TEXT")
	private String description;

	private String picture;

	@Enumerated(EnumType.STRING)
	@Column(nullable = false)
	private LocationType type;

	public Long getId() {
		return this.id;
	}

	public void setId(Long id) {
		this.id = id;
	}

	public String getName() {
		return this.name;
	}

	public void setName(String name) {
		this.name = name;
	}

	public String getDescription() {
		return this.description;
	}

	public void setDescription(String description) {
		this.description = description;
	}

	public String getPicture() {
		return this.picture;
	}

	public void setPicture(String picture) {
		this.picture = picture;
	}

	public LocationType getType() {
		return this.type;
	}

	public void setType(LocationType type) {
		this.type = type;
	}

	@Override
	public String toString() {
		return "Location(id=" + this.id + ", name='" + this.name + "', description='" + this.description + "', picture='" + this.picture + "', type='" + this.type + "')";
	}
}
