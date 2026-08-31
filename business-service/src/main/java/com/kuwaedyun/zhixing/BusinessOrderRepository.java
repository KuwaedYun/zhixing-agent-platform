package com.kuwaedyun.zhixing;

import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;

public interface BusinessOrderRepository extends JpaRepository<BusinessOrder, Long> {
    List<BusinessOrder> findByUserIdOrderByCreatedAtDesc(String userId);
}
