package com.kuwaedyun.zhixing;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Map;

import static org.hamcrest.Matchers.hasSize;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class BusinessApiTest {
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper json;
    @Autowired TicketRepository ticketRepository;

    @Test
    void exposesOrdersForRequestedUser() throws Exception {
        mvc.perform(get("/api/business/orders").param("userId", "demo-user"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$", hasSize(2)));
    }

    @Test
    void duplicateTicketRequestReturnsSameTicketAndPersistsOnce() throws Exception {
        String body = json.writeValueAsString(Map.of(
                "title", "VPN 无法连接",
                "description", "客户端报错",
                "category", "IT",
                "requestedBy", "demo-user"));
        String first = mvc.perform(post("/api/tickets")
                        .header("Idempotency-Key", "ticket-key-1")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        String second = mvc.perform(post("/api/tickets")
                        .header("Idempotency-Key", "ticket-key-1")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        long firstId = json.readTree(first).get("id").asLong();
        long secondId = json.readTree(second).get("id").asLong();
        org.junit.jupiter.api.Assertions.assertEquals(firstId, secondId);
        org.junit.jupiter.api.Assertions.assertEquals(1, ticketRepository.count());
    }
}
