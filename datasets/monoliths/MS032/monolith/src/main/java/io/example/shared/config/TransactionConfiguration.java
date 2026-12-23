package io.example.shared.config;

import org.neo4j.driver.Driver;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;
import org.springframework.data.neo4j.core.DatabaseSelectionProvider;
import org.springframework.data.neo4j.core.transaction.Neo4jTransactionManager;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;

import javax.sql.DataSource;

/**
 * The user and friend modules annotate their controllers with {@code @Transactional("transactionManager")}, which
 * resolved to the JDBC transaction manager in those services. The recommendation module uses plain
 * {@code @Transactional}, which resolved to the Neo4j transaction manager in its own service.
 */
@Configuration
public class TransactionConfiguration {

	@Bean(name = "transactionManager")
	public DataSourceTransactionManager transactionManager(DataSource dataSource) {
		return new DataSourceTransactionManager(dataSource);
	}

	@Bean
	@Primary
	public Neo4jTransactionManager neo4jTransactionManager(Driver driver,
			DatabaseSelectionProvider databaseSelectionProvider) {
		return new Neo4jTransactionManager(driver, databaseSelectionProvider);
	}
}
