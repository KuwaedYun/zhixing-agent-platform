package com.kuwaedyun.zhixing;

import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Configuration
public class DemoDataInitializer {
    @Bean
    CommandLineRunner seedOrders(BusinessOrderRepository orders) {
        return args -> {
            if (orders.count() > 0) return;
            BusinessOrder first = new BusinessOrder();
            first.setUserId("demo-user");
            first.setOrderNo("ZX-202608-001");
            first.setAmount(new BigDecimal("399.00"));
            first.setStatus("PAID");
            first.setCreatedAt(LocalDateTime.now().minusDays(2));
            orders.save(first);

            BusinessOrder second = new BusinessOrder();
            second.setUserId("demo-user");
            second.setOrderNo("ZX-202608-002");
            second.setAmount(new BigDecimal("129.00"));
            second.setStatus("PROCESSING");
            second.setCreatedAt(LocalDateTime.now().minusHours(6));
            orders.save(second);
        };
    }
}
