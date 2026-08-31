package com.kuwaedyun.zhixing;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class TicketService {
    private final TicketRepository tickets;

    public TicketService(TicketRepository tickets) {
        this.tickets = tickets;
    }

    @Transactional
    public Ticket create(String idempotencyKey, TicketCommand command) {
        return tickets.findByIdempotencyKey(idempotencyKey).orElseGet(() -> persist(idempotencyKey, command));
    }

    private Ticket persist(String idempotencyKey, TicketCommand command) {
        Ticket ticket = new Ticket();
        ticket.setTitle(command.title());
        ticket.setDescription(command.description());
        ticket.setCategory(command.category());
        ticket.setRequestedBy(command.requestedBy());
        ticket.setIdempotencyKey(idempotencyKey);
        try {
            return tickets.saveAndFlush(ticket);
        } catch (DataIntegrityViolationException race) {
            return tickets.findByIdempotencyKey(idempotencyKey).orElseThrow(() -> race);
        }
    }

    @Transactional(readOnly = true)
    public Ticket get(Long id) {
        return tickets.findById(id).orElseThrow(() -> new TicketNotFoundException(id));
    }

    public record TicketCommand(String title, String description, String category, String requestedBy) {}
}
