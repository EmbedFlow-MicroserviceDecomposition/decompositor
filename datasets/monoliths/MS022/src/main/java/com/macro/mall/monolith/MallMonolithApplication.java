package com.macro.mall.monolith;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.transaction.annotation.EnableTransactionManagement;

/**
 * Single entry point of the MS022 monolith (mall-admin + mall-portal + mall-search + mall-auth + mall-demo + gateway).
 */
@org.springframework.data.elasticsearch.repository.config.EnableElasticsearchRepositories("com.macro.mall.search.repository")
@org.springframework.data.mongodb.repository.config.EnableMongoRepositories("com.macro.mall.portal.repository")
@EnableCaching
@EnableScheduling
@EnableTransactionManagement
@MapperScan({"com.macro.mall.mapper", "com.macro.mall.dao", "com.macro.mall.portal.dao", "com.macro.mall.search.dao"})
@SpringBootApplication(scanBasePackages = "com.macro.mall")
public class MallMonolithApplication {
    public static void main(String[] args) {
        SpringApplication.run(MallMonolithApplication.class, args);
    }
}
