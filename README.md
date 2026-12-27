# Twiggy Genie 🍔

### AI-Powered Food Ordering Assistant using MCP

Twiggy Genie is an AI-powered food ordering application that allows users to discover restaurants, explore menus, manage carts, preview orders and place orders using natural language through an AI assistant and Model Context Protocol (MCP).

## Features

- AI-powered conversational food ordering using Gemini.
- Restaurant discovery across six Indian cities.
- Menu browsing with dietary and allergen restrictions.
- User-specific carts and order management.
- Order preview and explicit confirmation before placement.
- Order tracking and cancellation.
- MCP server exposing eight food-ordering tools.
- SQLite database with 120 restaurants and 3,000 dishes.
- Evaluation framework for sample user intents.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| AI | Google Gemini |
| Agent Integration | Model Context Protocol (MCP) |
| API Testing | Postman, Swagger, MCP Inspector |

## MCP Tools

1. search_restaurants
2. get_menu
3. add_to_cart
4. view_cart
5. preview_order
6. place_order
7. track_order
8. cancel_order

## Dataset

- 120 restaurants
- 3,000 dishes
- Six cities: Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune.
- 40 sample user intents.

## Project Setup

### 1. Clone the repository

```bash
git clone https://github.com/Iswarya952/twiggy-genie
cd twiggy-genie
```

### 2. Create virtual environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

Create `.env` in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never commit your actual API key.

### 5. Initialize database and dataset

```bash
python -m backend.seed
```

### 6. Start backend

```bash
uvicorn backend.main:app --reload
```

Backend documentation: http://127.0.0.1:8000/docs

### 7. Start MCP server

Open another terminal:

```bash
python -m mcp_server.server
```

### 8. Start frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Evaluation

25 sample evaluation runs completed without runtime errors.

- Runtime completion: 25/25
- Runtime errors: 0
- Average tool calls: 5.16
- Average latency: 45.26 seconds

See `evals/EVALUATION.md` and evaluation JSON files for details.

Runtime completion does not independently establish task success or zero constraint violations.

## Safety

- Dietary and allergen checks before adding dishes.
- Order preview required before order placement.
- Confirmation IDs expire after 10 minutes.
- Closed restaurants cannot accept orders.
- Restaurant and dish data are treated as untrusted input.

## Project Structure

```text
twiggy-genie/
├── backend/
├── mcp_server/
├── frontend/
├── dataset/
├── evals/
├── requirements.txt
├── README.md
└── .gitignore
```

## Future Improvements

- Delivery ETA calculation and filtering.
- Production-grade authentication.
- Remote MCP deployment with HTTP Bearer authentication.
- Improved evaluation metrics and automated guardrail tests.
- Production deployment and monitoring.

## AI Usage

Google Gemini is used for natural-language understanding and tool selection. MCP connects the AI agent to the food commerce operations.

For detailed information about AI-assisted development,
see [AI_USAGE.md](./AI_USAGE.md).

### Test Login
No separate username/password login is required.
Users create a food preference profile to start ordering.
## License

MIT

