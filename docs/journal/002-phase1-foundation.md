# Phase 1 — Foundation Hardening & Resume Management

## What We Built

### Global Error Handlers (`app/core/error_handlers.py`)

**Problem:** Every route handler had try/except blocks duplicating the same error-handling logic.

**Solution:** Register global exception handlers on the FastAPI app. Now, when any service raises `ValueError`, it's automatically converted to a 400 Bad Request JSON response — routes stay clean and focused on the happy path.

**Key concept — Error Boundary Pattern:** Errors bubble up from services → routes → global handlers. Each layer can either handle the error or let it propagate. Global handlers are the last line of defense.

### Request Logging Middleware

**Problem:** No visibility into which requests are hitting the API or how long they take.

**Solution:** A middleware that logs every request with method, path, status code, and duration in milliseconds. Also adds an `X-Process-Time-Ms` header to responses.

**Key concept — Middleware Onion Model:** Middleware wraps every request like layers of an onion. Request passes through each layer going IN, hits the route handler, then passes through each layer going OUT.

### CORS Middleware

**Problem:** Browsers block cross-origin requests by default. No frontend can call the API without CORS headers.

**Solution:** Added `CORSMiddleware` allowing all origins (restricted in production).

### Resume CRUD Operations

**Problem:** Users could upload resumes but couldn't list or delete them.

**Solution:** Added `GET /resumes` (list), `GET /resumes/{id}` (get one), and `DELETE /resumes/{id}` (delete).

**Key concept — IDOR Prevention:** The delete endpoint filters by BOTH resume ID AND user ID. Without this, user A could delete user B's resume by guessing the ID.

---

## Architecture Decision: Layered Architecture

```
HTTP Request
    → API Layer (thin: parse request, call service)
        → Service Layer (thick: business logic, authorization)
            → Data Layer (database operations)
        ← Service returns result
    ← API Layer formats response
HTTP Response
```

**Why:** Each layer has one job. This makes the code testable, maintainable, and understandable.

## Lessons Learned

1. **Global error handlers eliminate boilerplate.** Instead of 7 try/except blocks across 7 routes, we have 3 handlers that cover everything.

2. **MongoDB projections save bandwidth.** Using `{"text": 0}` in the list query skips the resume text field, making the response much smaller.

3. **Status codes are a convention, not just a number.** 201 for creation, 204 for deletion, 400 for validation errors — these help API consumers understand what happened without reading the response body.

## What I Would Study Next

- REST API design principles (Richardson Maturity Model)
- HTTP status codes and when to use each one
- CORS in depth (preflight requests, credentials)
- Middleware patterns in web frameworks
