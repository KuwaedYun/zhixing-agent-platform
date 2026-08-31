package com.kuwaedyun.zhixing;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Entity
@Table(name = "business_order", indexes = {
        @Index(name = "idx_business_order_user_created", columnList = "userId,createdAt")
})
@Getter @Setter @NoArgsConstructor
public class BusinessOrder {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false)
    private String userId;
    @Column(nullable = false, unique = true)
    private String orderNo;
    @Column(nullable = false, precision = 12, scale = 2)
    private BigDecimal amount;
    @Column(nullable = false)
    private String status;
    @Column(nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
