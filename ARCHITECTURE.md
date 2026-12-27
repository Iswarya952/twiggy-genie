# Twiggy Genie – System Architecture

## 1. Overview

Twiggy Genie is a conversational food-ordering system built using React, FastAPI, Google Gemini and Model Context Protocol (MCP).

Users interact with the AI assistant using natural language. The agent selects appropriate MCP tools to search restaurants, retrieve menus, manage carts and process orders.

## 2. Architecture Diagram

```text
             USER
               |
               v
       REACT FRONTEND
          (Vite)
               |
               v
        FASTAPI BACKEND
               |
          /          \
         v            v
    GEMINI AI       SQLITE DB
      AGENT         (SQLAlchemy)
         |
         v
      MCP CLIENT
         |
         v
     MCP SERVER
         |
         v
    COMMERCE TOOLS
         |
         v
      SQLITE DB
```

## 3. Technology Components

### Frontend
- React for the user interface.
- Vite for development and building.
- Axios for backend API communication.
- Displays chat messages, cart details and order confirmation.

### Backend
- FastAPI provides REST endpoints.
- SQLAlchemy manages database operations.
- Pydantic validates request data.
- Token-based user identification.

### AI Agent
- Google Gemini understands natural-language requests.
- Gemini selects tools based on the user's request.
- The agent executes MCP tools and returns results.
- The system asks for confirmation before placing orders.

### MCP Server
The MCP server exposes eight tools:

- search_restaurants
- get_menu
- add_to_cart
- view_cart
- preview_order
- place_order
- track_order
- cancel_order

### Database
SQLite stores:
- Users
- Restaurants
- Dishes
- Carts
- Cart items
- Orders
- Order items
- Order previews

## 4. Order Lifecycle

```text
PLACED
   |
   v
ACCEPTED
   |
   v
PREPARING
   |
   v
OUT_FOR_DELIVERY
   |
   v
DELIVERED
```

Orders can be cancelled while they are in eligible early states.

## 5. Order Confirmation Flow

1. User requests food.
2. Gemini identifies the required restaurant and dish.
3. MCP tools add permitted items to the cart.
4. User receives a cart preview.
5. Backend generates a confirmation ID.
6. User explicitly confirms the order.
7. Backend validates the confirmation ID and cart.
8. Order is created and cart items are cleared.

Confirmation IDs are user-specific, expire after 10 minutes and cannot be reused.

## 6. Security and Guardrails

- Bearer-token-based user identification in commerce APIs.
- Dietary preference validation.
- Allergen validation before adding items.
- Jain-friendly dish validation.
- Closed restaurant checks.
- Budget checks during order preview.
- Explicit confirmation before order placement.
- Restaurant and dish data must be treated as untrusted data.

## 7. Design Decisions

- SQLite was selected for simple local development and deployment.
- FastAPI provides lightweight REST APIs.
- MCP provides a standard interface between the AI agent and commerce tools.
- Gemini handles natural-language understanding and tool selection.
- The commerce backend independently validates important ordering constraints instead of relying only on the AI model.

## 8. Current Limitations

- Delivery ETA filtering is not fully implemented.
- Production signup and login need further improvement.
- Remote MCP transport-level authentication needs final verification.
- Evaluation runtime completion is not the same as task success.
- The order simulator advances status through API calls rather than a real delivery integration.

## 9. Future Scope

- Production authentication and user address management.
- Delivery distance and ETA calculation.
- Remote MCP deployment.
- Automated evaluation of task success and constraint violations.
- Real-time order status updates.
- Production monitoring and deployment.