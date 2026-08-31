package com.kuwaedyun.zhixing;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class BusinessController {
    private final TicketService ticketService;
    private final TicketRepository ticketRepository;
    private final BusinessOrderRepository orders;

    public BusinessController(TicketService ticketService, TicketRepository ticketRepository, BusinessOrderRepository orders) {
        this.ticketService = ticketService;
        this.ticketRepository = ticketRepository;
        this.orders = orders;
    }

    @GetMapping("/business/orders")
    public List<BusinessOrder> orders(@RequestParam String userId) {
        return orders.findByUserIdOrderByCreatedAtDesc(userId);
    }

    @GetMapping("/business/stats")
    public Map<String, Object> stats() {
        return Map.of("openTickets", ticketRepository.count(), "system", "zhixing-business");
    }

    public record TicketReq(
            @NotBlank @Size(max = 200) String title,
            @Size(max = 2000) String description,
            @Size(max = 64) String category,
            @Size(max = 64) String requestedBy) {}

    @PostMapping("/tickets")
    public Ticket create(
            @RequestHeader("Idempotency-Key") String idempotencyKey,
            @Valid @RequestBody TicketReq request) {
        return ticketService.create(idempotencyKey, new TicketService.TicketCommand(
                request.title(),
                request.description() == null ? "" : request.description(),
                request.category() == null ? "GENERAL" : request.category(),
                request.requestedBy() == null ? "agent-user" : request.requestedBy()));
    }

    @GetMapping("/tickets/{id}")
    public Ticket get(@PathVariable Long id) {
        return ticketService.get(id);
    }

    @ExceptionHandler(TicketNotFoundException.class)
    ResponseEntity<?> notFound(TicketNotFoundException error) {
        return ResponseEntity.status(404).body(Map.of("message", error.getMessage()));
    }
}
