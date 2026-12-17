# FastAPI Ticket War Simulation

A learning project that simulates a ticket-war waiting room using **FastAPI, Server-Sent Events (SSE), and a shared FIFO queue**.

The project demonstrates how a waiting-room system can control admission during high-demand events, manage limited concurrent access, and issue time-limited checkout permissions.

It consists of two independent FastAPI applications:

- **Ticket Server** — manages queue state, admission capacity, expiration, and checkout validation.
- **Ticket Client** — serves the web interface, manages browser sessions, and relays requests between the browser and Ticket Server.

> **Project status:** Educational prototype. This implementation uses in-memory storage and is not intended for production workloads.

## Features

- Shared FIFO queue across multiple users.
- Real-time queue updates using Server-Sent Events (SSE).
- Configurable concurrent admission capacity.
- Time-limited admission claims.
- Time-limited checkout tokens.
- Server-side admission validation.
- Automatic promotion of the next waiting users when admission slots become available.
- Separation between the queue engine and web application.
- HTML templates, CSS, and JavaScript organized separately from Python application code.

## Architecture

The system consists of two independent FastAPI applications.

```text
                    Browser
                       |
                       | HTTP / SSE
                       v
              +-------------------+
              |   Ticket Client   |
              |    FastAPI :8001  |
              |                   |
              | - Web pages       |
              | - Static assets   |
              | - Browser cookies |
              | - API proxy       |
              +-------------------+
                       |
                       | HTTP / SSE
                       v
              +-------------------+
              |   Ticket Server   |
              |    FastAPI :8000  |
              |                   |
              | - Queue Manager   |
              | - FIFO scheduling |
              | - Admission       |
              | - Token validation|
              +-------------------+
```

### 1. Ticket Server

The Ticket Server is the core queue engine. It owns the queue state and makes all admission decisions.

Responsibilities:

- Register new queue entries.
- Assign sequence numbers to maintain FIFO ordering.
- Track queue and admission states.
- Enforce admission capacity.
- Promote waiting users when slots become available.
- Manage admission and checkout expiration.
- Issue and validate checkout tokens.
- Release admission slots after checkout completion or expiration.

The queue state is currently stored in Python memory.

### 2. Ticket Client

The Ticket Client provides the browser-facing application.

Responsibilities:

- Serve HTML pages using Jinja2 templates.
- Serve static CSS and JavaScript files.
- Manage browser session cookies.
- Forward API requests to the Ticket Server.
- Relay SSE events from the Ticket Server to the browser.
- Validate admission before serving the checkout page.

The client acts as a lightweight web gateway or Backend-for-Frontend (BFF).

## Project Structure

```text
.
├── ticket_server/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── admission.py
│   │   │       └── queue.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── schemas/
│   │   │   └── admission.py
│   │   ├── services/
│   │   │   └── queue_manager.py
│   │   └── main.py
│   └── requirements.txt
│
├── ticket_client/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── admission.py
│   │   │       └── queue.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── services/
│   │   │   └── ticket_server.py
│   │   ├── static/
│   │   │   ├── css/
│   │   │   │   └── app.css
│   │   │   └── js/
│   │   │       ├── checkout.js
│   │   │       └── waiting_room.js
│   │   ├── templates/
│   │   │   ├── checkout.html
│   │   │   └── waiting_room.html
│   │   ├── web/
│   │   │   └── routes/
│   │   │       └── pages.py
│   │   └── main.py
│   └── requirements.txt
│
└── README.md
```

## Queue Lifecycle

Each user progresses through a server-managed state machine.

| State | Description |
|---|---|
| `WAITING` | User is registered in the FIFO queue and waiting for admission. |
| `ADMITTED` | An admission slot has been assigned. The user must claim it before the deadline. |
| `TOKEN_ISSUED` | The user has successfully claimed admission and received a checkout token. |
| `COMPLETED` | The simulated checkout has been completed. |
| `EXPIRED` | The admission opportunity or checkout token has expired. |

### Queue Flow

```mermaid
flowchart TD
    A[User joins queue] --> B[WAITING]
    B --> C{Admission slot available?}
    C -- No --> B
    C -- Yes --> D[ADMITTED]
    D --> E{Claim before deadline?}
    E -- No --> F[EXPIRED]
    F --> C
    E -- Yes --> G[TOKEN_ISSUED]
    G --> H{Checkout completed?}
    H -- Yes --> I[COMPLETED]
    H -- No, token expires --> F
    I --> C
```

**Important:** Waiting time does not determine admission expiration. The expiration deadline starts when the user receives admission or a checkout token, not when the user initially joins the queue.

## Request Flow

### 1. Join Queue

The browser sends:

```http
POST /api/join
```

The Ticket Client forwards the request to:

```http
POST /queue/join
```

The Ticket Server creates a queue entry and assigns a sequence number.

The returned queue ID is stored by the Ticket Client in an HttpOnly cookie.

### 2. Subscribe to Queue Updates

The browser opens an SSE connection:

```javascript
const source = new EventSource("/api/events");
```

The Ticket Client opens an upstream SSE connection to the Ticket Server and relays events to the browser.

Example event data:

```json
{
  "status": "WAITING",
  "position": 12
}
```

When the user's turn arrives, the server sends an `ADMITTED` state update.

### 3. Claim Admission

The browser sends:

```http
POST /api/claim
```

The Ticket Client reads the queue ID from the browser cookie and forwards it to:

```http
POST /admission/claim
```

The Ticket Server validates the queue state and claim deadline.

If valid, it issues a checkout token and changes the state to `TOKEN_ISSUED`.

The Ticket Client stores the token in an HttpOnly cookie.

### 4. Validate Checkout Access

The browser navigates to:

```http
GET /checkout
```

Before serving the checkout page, the Ticket Client asks the Ticket Server to validate the admission token:

```http
POST /admission/validate
```

The checkout page is returned only if the token is valid.

### 5. Complete Checkout

The browser sends:

```http
POST /api/complete
```

The Ticket Client forwards the token to:

```http
POST /admission/complete
```

The Ticket Server marks the queue entry as `COMPLETED`, releases the admission slot, and promotes the next waiting user.

## Server-Sent Events (SSE)

SSE is used to deliver queue updates from the server to connected browsers.

Unlike polling from the browser, SSE maintains a persistent HTTP connection through which the server can send events as queue state changes.

In this project:

1. The browser connects to the Ticket Client using `EventSource`.
2. The Ticket Client opens an upstream SSE connection to the Ticket Server.
3. The Ticket Server monitors queue state.
4. When a user's state changes, it emits a `queue_update` event.
5. The Ticket Client relays the event to the browser.
6. JavaScript updates the waiting-room interface.

This demonstrates a simple real-time notification architecture using standard HTTP.

## Tech Stack

- **Python**
- **FastAPI**
- **Uvicorn**
- **HTTPX**
- **Server-Sent Events (SSE)**
- **Jinja2**
- **HTML, CSS, JavaScript**

## Getting Started

### Prerequisites

- Python 3.10+
- pip
- A modern browser with EventSource support

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_REPOSITORY_DIRECTORY>
```

### 2. Install Ticket Server Dependencies

Open a terminal:

```bash
cd ticket_server

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

On Windows PowerShell, activate the environment using:

```powershell
.venv\Scripts\Activate.ps1
```

Start the Ticket Server:

```bash
uvicorn app.main:app --reload --port 8000
```

### 3. Install Ticket Client Dependencies

Open another terminal from the project root:

```bash
cd ticket_client

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Configure the Ticket Client to connect to the Ticket Server:

```bash
TICKET_SERVER_URL=http://localhost:8000
```

Start the Ticket Client:

```bash
uvicorn app.main:app --reload --port 8001
```

### 4. Open the Application

Visit:

```text
http://localhost:8001
```

The waiting room should automatically register a new queue entry.

### 5. Simulate Multiple Users

To simulate multiple independent users, use separate browser profiles or private/incognito sessions.

For example:

- Chrome normal window
- Chrome Incognito
- Firefox
- Another browser profile

**Note:** The current demo uses browser cookies for queue and admission identity. Multiple tabs within the same browser profile share cookies and therefore are not isolated users. Use separate browser profiles for independent sessions.

## Configuration

The Ticket Server exposes configuration for the admission mechanism, including:

| Setting | Purpose |
|---|---|
| `admission_capacity` | Maximum number of active admission slots. |
| `admission_claim_seconds` | Time allowed to claim an admission slot. |
| `checkout_token_seconds` | Lifetime of a checkout token. |
| `sse_poll_seconds` | Interval used by the server-side SSE status check. |

Check `ticket_server/app/core/config.py` for the current default values.

The Ticket Client connection settings are defined in `ticket_client/app/core/config.py`.

## Design Considerations

### FIFO Fairness

Each queue entry receives a monotonically increasing sequence number. The server uses this sequence to determine which waiting user should receive the next available admission slot.

### Admission Capacity

The system separates queue registration from admission.

A user can remain in `WAITING` without consuming an admission slot. Admission capacity is consumed only when the user becomes eligible for admission.

### Expiration and Slot Release

Admission and checkout permissions are time-limited.

Expired entries must no longer consume active admission capacity. The next eligible user can then be promoted.

### Concurrency Control

The current QueueManager uses `asyncio.Lock` to protect state-changing operations within a single server process.

This helps prevent concurrent operations from modifying the in-memory queue state simultaneously.

## Current Limitations

This project is intentionally kept simple to focus on queue behavior and communication flow.

Known limitations include:

- **In-memory storage:** Queue state is lost when the Ticket Server restarts.
- **Single-process assumption:** The in-memory queue and `asyncio.Lock` are not shared across multiple Uvicorn workers or server instances.
- **No persistent user identity:** Queue identity is based on demo session cookies rather than a complete authentication system.
- **Browser session limitations:** Cookies are shared between tabs within the same browser profile.
- **Limited security controls:** Production-grade CSRF protection, rate limiting, abuse prevention, and comprehensive session management are not implemented.
- **No real payment integration:** Checkout is simulated and does not purchase an actual ticket.
- **SSE scalability:** The current SSE implementation is designed for demonstration, not large-scale connection management.

## Possible Future Improvements

Potential next steps for evolving the prototype:

- Replace in-memory queue storage with Redis.
- Implement atomic queue promotion and admission claiming using Redis transactions or Lua scripts.
- Support multiple Ticket Server instances.
- Introduce persistent session and queue storage.
- Improve per-tab or per-session identity management.
- Add automated tests for concurrent joins, claims, expiration, and checkout completion.
- Add metrics and observability using Prometheus and Grafana.
- Introduce a more robust distributed admission and lease management mechanism.

## Learning Objectives

This project explores several backend engineering concepts:

- FIFO scheduling and queue management.
- Real-time communication with SSE.
- HTTP API design and service-to-service communication.
- Session and token lifecycle management.
- Concurrency control with asynchronous Python.
- Admission control and resource allocation.
- State transitions and expiration handling.
- Separation of concerns between a web client and a queue engine.

## Disclaimer

This repository is an educational simulation intended to explore the architecture and mechanics of a high-demand ticket waiting room.

It is not a production-ready ticketing platform and should not be used to manage real ticket sales, payments, or sensitive user data without substantial additional engineering and security work.