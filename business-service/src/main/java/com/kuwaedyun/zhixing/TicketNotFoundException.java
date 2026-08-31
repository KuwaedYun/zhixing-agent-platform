package com.kuwaedyun.zhixing;

public class TicketNotFoundException extends RuntimeException {
    public TicketNotFoundException(Long id) {
        super("ticket not found: " + id);
    }
}
