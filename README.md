# 🍽️ Safe Plate

A full-stack application built with **FastAPI** (Python) backend and **React** (Vite) frontend.

## Project Structure

```
├── backend/          # Python FastAPI backend
│   ├── main.py       # API entry point
│   ├── requirements.txt
│   └── .env.example
├── frontend/         # React Vite frontend
│   ├── src/
│   │   ├── api/      # API integration layer
│   │   ├── App.jsx
│   │   └── ...
│   └── package.json
└── README.md
```

## Prerequisites

- Python 3.10+
- Node.js 18+
- npm or yarn

## Setup & Running

### Backend

1. Navigate to backend directory:
   ```bash
   cd backend
   ```

2. Create virtual environment:
   ```bash
   python -m venv venv
   ```

3. Activate virtual environment:
   - Windows: `venv\Scripts\activate`
   - macOS/Linux: `source venv/bin/activate`

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. (Optional) Copy environment file:
   ```bash
   cp .env.example .env
   ```

6. Run the server:
   ```bash
   python main.py
   ```

The backend API will be available at `http://localhost:8000`

API Documentation: `http://localhost:8000/docs`

### Frontend

1. Navigate to frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Run development server:
   ```bash
   npm run dev
   ```

The frontend will be available at `http://localhost:5173`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/items` | Get all items |
| POST | `/api/items` | Create new item |
| GET | `/api/items/{id}` | Get item by ID |
| DELETE | `/api/items/{id}` | Delete item |

## Development

### Running Both Services

Open two terminal windows:

**Terminal 1 (Backend):**
```bash
cd backend
python main.py
```

**Terminal 2 (Frontend):**
```bash
cd frontend
npm run dev
```

### Frontend-Backend Integration

The frontend is configured to proxy `/api` requests to the backend via Vite's proxy configuration. This means:
- In development, requests to `/api/*` are forwarded to `http://localhost:8000`
- CORS is configured in the backend to allow requests from the frontend origin

## Team

**Runtime Rebels** - DU Hacks 5.0
