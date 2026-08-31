package com.kuwaedyun.zhixing;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

@Entity
@Table(name = "ticket")
@Getter @Setter @NoArgsConstructor
public class Ticket {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false, length = 200)
    private String title;
    @Column(nullable = false, length = 2000)
    private String description = "";
    @Column(nullable = false, length = 64)
    private String category = "GENERAL";
    @Column(nullable = false, length = 64)
    private String requestedBy = "agent-user";
    @Column(nullable = false, length = 32)
    private String status = "OPEN";
    @Column(nullable = false, unique = true, length = 128)
    private String idempotencyKey;
    @Column(nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();
}
