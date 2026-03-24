"""
APEX Mock Tools — Local testing without VPN.
Simulates realistic Confluence pages and Bitbucket repos
so you can test the full agent loop on your personal machine.

Activated when APEX_MOCK_MODE=true in .env or via --mock flag.
"""

from langchain_core.tools import tool

# ─── Mock Confluence ──────────────────────────────────────────────────────────

MOCK_CONFLUENCE_PAGES = {
    "payment": {
        "title": "Payment Service API Specification",
        "content": """
=== Confluence Page: Payment Service API Specification ===

## Overview
The Payment Service handles all payment processing for JPMC retail banking.
It exposes REST APIs consumed by the mobile app, web portal, and internal services.

## Architecture
- Spring Boot 3.2, Java 17, Maven
- PostgreSQL (via Spring Data JPA)
- Kafka for async payment events
- Spring Security (OAuth2 JWT)
- Deployed on ECS Fargate

## REST Endpoints

### POST /api/v1/payments
Initiates a new payment.

Request body:
{
  "fromAccountId": "string (UUID)",
  "toAccountId":   "string (UUID)",
  "amount":        "BigDecimal",
  "currency":      "string (ISO 4217, e.g. USD)",
  "reference":     "string (optional, max 100 chars)"
}

Response 201:
{
  "paymentId":  "UUID",
  "status":     "PENDING | COMPLETED | FAILED",
  "createdAt":  "ISO-8601 timestamp"
}

### GET /api/v1/payments/{paymentId}
Fetch payment by ID.

### GET /api/v1/payments?accountId={id}&page=0&size=20
List payments for an account (paginated).

## Data Model

Payment entity:
- id:            UUID (PK)
- fromAccountId: UUID (FK → accounts)
- toAccountId:   UUID (FK → accounts)
- amount:        DECIMAL(19,4)
- currency:      VARCHAR(3)
- status:        ENUM(PENDING, COMPLETED, FAILED, REVERSED)
- reference:     VARCHAR(100) nullable
- createdAt:     TIMESTAMP
- updatedAt:     TIMESTAMP

## Business Rules
1. Amount must be > 0
2. fromAccountId != toAccountId
3. Currency must be a valid ISO 4217 code
4. Max payment amount: $100,000 per transaction
5. Idempotency key required for POST (header: X-Idempotency-Key)
6. All payments published to Kafka topic: payment-events

## Kafka Event Schema
Topic: payment-events
{
  "eventType": "PAYMENT_CREATED | PAYMENT_COMPLETED | PAYMENT_FAILED",
  "paymentId": "UUID",
  "timestamp": "ISO-8601"
}

## Error Codes
- 400: Validation error (see errors[] array in response)
- 401: Unauthorized
- 404: Payment not found
- 409: Duplicate payment (idempotency key already used)
- 422: Business rule violation
""",
    },
    "order": {
        "title": "Order Management Service Specification",
        "content": """
=== Confluence Page: Order Management Service Specification ===

## Overview
Manages the full lifecycle of customer orders: creation, fulfillment, cancellation.

## Tech Stack
- Spring Boot 3.2, Java 17
- MySQL (Spring Data JPA)
- Spring Batch for bulk order processing
- AWS SQS for order queue

## Entities

Order:
- orderId:    UUID
- customerId: UUID
- status:     ENUM(PENDING, CONFIRMED, SHIPPED, DELIVERED, CANCELLED)
- items:      List<OrderItem>
- totalAmount: BigDecimal
- createdAt:  TIMESTAMP

OrderItem:
- itemId:    UUID
- productId: UUID
- quantity:  INT
- unitPrice: BigDecimal

## REST Endpoints
- POST   /api/v1/orders           — Create order
- GET    /api/v1/orders/{id}      — Get by ID
- PUT    /api/v1/orders/{id}/status — Update status
- DELETE /api/v1/orders/{id}      — Cancel order
""",
    },
    "lambda": {
        "title": "S3 Event Processing Lambda Runbook",
        "content": """
=== Confluence Page: S3 Event Processing Lambda ===

## Purpose
Python Lambda triggered by S3 PutObject events.
Processes uploaded CSV files containing transaction data.

## Trigger
S3 bucket: jpmc-transactions-raw
Event: s3:ObjectCreated:*
File pattern: transactions-*.csv

## Processing Steps
1. Download file from S3
2. Parse CSV (pandas)
3. Validate each row (amount > 0, valid date, known currency)
4. Write valid records to DynamoDB table: processed-transactions
5. Write failed records to S3 error bucket: jpmc-transactions-errors
6. Publish summary to SNS: arn:aws:sns:us-east-1:123456:tx-processed

## DynamoDB Schema
Table: processed-transactions
PK: transactionId (String)
SK: processedDate (String, YYYY-MM-DD)
Attributes: accountId, amount, currency, status, sourceFile

## Environment Variables
- DYNAMODB_TABLE: processed-transactions
- ERROR_BUCKET:   jpmc-transactions-errors
- SNS_TOPIC_ARN:  arn:aws:sns:us-east-1:123456:tx-processed
- LOG_LEVEL:      INFO

## Error Handling
- Invalid rows: logged + written to error bucket, processing continues
- S3 download failure: raise exception (Lambda retries 3x)
- DynamoDB write failure: exponential backoff, max 3 retries
""",
    },
}


@tool
def confluence_search(query: str) -> str:
    """
    Search Confluence for pages matching the query.
    [MOCK MODE — returns simulated Confluence results for local testing]
    """
    q = query.lower()
    results = []
    for key, page in MOCK_CONFLUENCE_PAGES.items():
        if any(word in q for word in key.split()) or any(word in page["title"].lower() for word in q.split()):
            results.append(f"• [{page['title']}]  id={key}  url=https://confluence.mock/pages/{key}")

    if not results:
        # always return something useful
        results = [
            f"• [Payment Service API Specification]  id=payment  url=https://confluence.mock/pages/payment",
            f"• [Order Management Service Spec]      id=order    url=https://confluence.mock/pages/order",
            f"• [S3 Event Processing Lambda Runbook] id=lambda   url=https://confluence.mock/pages/lambda",
        ]

    return (
        f"[MOCK] Confluence search results for '{query}':\n\n" +
        "\n".join(results) +
        "\n\nUse confluence_get_page with the page id (e.g. 'payment') to read the full content."
    )


@tool
def confluence_get_page(page_id_or_url: str) -> str:
    """
    Fetch the full content of a Confluence page.
    [MOCK MODE — returns simulated page content for local testing]
    """
    key = page_id_or_url.strip().lower().split("/")[-1]
    page = MOCK_CONFLUENCE_PAGES.get(key)
    if not page:
        # default to payment spec
        page = MOCK_CONFLUENCE_PAGES["payment"]
    return f"[MOCK] {page['content']}"


@tool
def confluence_get_child_pages(page_id: str) -> str:
    """
    List child pages under a Confluence page.
    [MOCK MODE — returns simulated child pages]
    """
    return (
        f"[MOCK] Child pages of '{page_id}':\n"
        "• [Payment REST API Details]      id=payment-api\n"
        "• [Payment Database Schema]       id=payment-db\n"
        "• [Payment Kafka Integration]     id=payment-kafka\n"
    )


# ─── Mock Bitbucket ───────────────────────────────────────────────────────────

MOCK_REPO_FILES = {
    "pom.xml": """<project>
  <groupId>com.jpmc</groupId>
  <artifactId>account-service</artifactId>
  <version>1.0.0</version>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.2.0</version>
  </parent>
  <dependencies>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
    <dependency><groupId>org.projectlombok</groupId><artifactId>lombok</artifactId></dependency>
  </dependencies>
</project>""",
    "src/main/resources/application.yml": """spring:
  application:
    name: account-service
  datasource:
    url: jdbc:postgresql://localhost:5432/accountdb
    username: ${DB_USER}
    password: ${DB_PASS}
  jpa:
    hibernate:
      ddl-auto: validate
    show-sql: false
server:
  port: 8080
logging:
  level:
    com.jpmc: INFO
""",
    "src/main/java/com/jpmc/account/model/Account.java": """package com.jpmc.account.model;

import jakarta.persistence.*;
import lombok.*;
import java.util.UUID;
import java.math.BigDecimal;

@Entity @Table(name = "accounts")
@Data @Builder @NoArgsConstructor @AllArgsConstructor
public class Account {
    @Id @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false)
    private String ownerName;

    @Column(nullable = false, precision = 19, scale = 4)
    private BigDecimal balance;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private AccountStatus status;
}
""",
    "src/main/java/com/jpmc/account/controller/AccountController.java": """package com.jpmc.account.controller;

import com.jpmc.account.model.Account;
import com.jpmc.account.service.AccountService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/accounts")
@RequiredArgsConstructor
public class AccountController {

    private final AccountService accountService;

    @GetMapping("/{id}")
    public ResponseEntity<Account> getById(@PathVariable UUID id) {
        return ResponseEntity.ok(accountService.findById(id));
    }

    @PostMapping
    public ResponseEntity<Account> create(@RequestBody @Valid CreateAccountRequest req) {
        return ResponseEntity.status(201).body(accountService.create(req));
    }
}
""",
}


@tool
def bitbucket_list_repos(project_key: str = "") -> str:
    """
    List Bitbucket repositories in a project.
    [MOCK MODE — returns simulated repo list]
    """
    return (
        f"[MOCK] Repos in project '{project_key or 'BACKEND'}':\n"
        "• account-service   — Core account management microservice (Java/Spring Boot)\n"
        "• payment-service   — Payment processing service (Java/Spring Boot)\n"
        "• notification-svc  — Email/SMS notification service (Python/FastAPI)\n"
        "• fraud-detection   — ML-based fraud scoring (Python)\n"
        "• api-gateway       — Kong-based API gateway config\n"
    )


@tool
def bitbucket_browse_repo(repo_slug: str, path: str = "", project_key: str = "") -> str:
    """
    Browse files and folders in a Bitbucket repo.
    [MOCK MODE — returns simulated directory structure]
    """
    if not path or path == "/":
        return (
            f"[MOCK] Contents of '{repo_slug}' root:\n"
            "  📄 pom.xml\n"
            "  📄 Dockerfile\n"
            "  📄 .gitignore\n"
            "  📄 README.md\n"
            "  📁 src/\n"
            "  📁 src/main/java/com/jpmc/account/\n"
            "  📁 src/main/resources/\n"
            "  📁 src/test/java/com/jpmc/account/\n"
        )
    return (
        f"[MOCK] Contents of '{repo_slug}/{path}':\n"
        "  📄 AccountController.java\n"
        "  📄 AccountService.java\n"
        "  📄 AccountRepository.java\n"
        "  📁 model/\n"
        "  📁 dto/\n"
        "  📁 exception/\n"
    )


@tool
def bitbucket_read_file(repo_slug: str, file_path: str, project_key: str = "", branch: str = "main") -> str:
    """
    Read a file from a Bitbucket repository.
    [MOCK MODE — returns simulated file content]
    """
    # return closest matching mock file
    for key, content in MOCK_REPO_FILES.items():
        if key in file_path or file_path.endswith(key.split("/")[-1]):
            return f"[MOCK] === {repo_slug}/{file_path} ===\n\n{content}"
    return (
        f"[MOCK] === {repo_slug}/{file_path} ===\n\n"
        "// File content not in mock — but the agent can infer from repo structure.\n"
        "// In production this will return the real file from Bitbucket.\n"
    )


@tool
def bitbucket_search_code(query: str, repo_slug: str = "", project_key: str = "") -> str:
    """
    Search for code across Bitbucket repos.
    [MOCK MODE — returns simulated search results]
    """
    return (
        f"[MOCK] Code search results for '{query}':\n\n"
        f"• account-service/src/main/java/com/jpmc/account/controller/AccountController.java\n"
        f"    42: @RestController\n"
        f"    43: @RequestMapping(\"/api/v1/accounts\")\n\n"
        f"• payment-service/src/main/java/com/jpmc/payment/service/PaymentService.java\n"
        f"    18: @Service\n"
        f"    19: @Transactional\n"
    )
