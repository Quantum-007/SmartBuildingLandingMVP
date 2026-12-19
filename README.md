# QuantumEstate Smart Building MVP

QuantumEstate is a smart building management platform for owners, superintendents, and employees. The MVP combines a React dashboard for operations, energy, maintenance, robotics, and occupant wellness with a Flask API for authentication, buildings, devices, and related records.

## Architecture

```
.
├── frontend/                 React + Vite dashboard
│   ├── src/
│   │   ├── pages/            Route-level screens
│   │   ├── components/       Dashboards, 3D views, and UI
│   │   ├── contexts/         Auth and theme providers
│   │   ├── services/         API helpers
│   │   └── tests/            Vitest suites
│   ├── package.json
│   └── vite.config.js
├── backend/                  Flask API
│   ├── src/
│   │   ├── main.py           App factory, CORS, JWT, SQLite
│   │   ├── models/           SQLAlchemy models
│   │   └── routes/           REST blueprints under /api/v1
│   ├── tests/
│   └── requirements.txt
└── README.md
```

The frontend talks to the backend at `http://localhost:5000/api/v1` by default. Override that with `VITE_API_BASE_URL`.

Default local admin account:

- Email: `admin@quantumestate.com`
- Password: `admin123`

## Prerequisites

- Node.js 20+
- npm 10+
- Python 3.10+

## Run locally

### Backend

```bash
cd backend
python3 -m pip install -r requirements.txt
python3 src/main.py
```

The API listens on [http://localhost:5000](http://localhost:5000). Useful checks:

- `GET /api/health`
- `POST /api/v1/auth/login`
- `GET /api/v1/buildings`

SQLite data is stored in `backend/src/database/app.db`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The dashboard is served at [http://localhost:3000](http://localhost:3000).

From the repository root you can also run:

```bash
npm run backend
npm run dev
npm run build
```

## Tests

Frontend:

```bash
cd frontend
npm test
```

Backend:

```bash
python3 -m unittest discover -s backend/tests -v
```

From the repository root:

```bash
npm test
```

## Production build

```bash
cd frontend
npm run build
npm run preview
```

## API overview

| Area | Prefix |
| --- | --- |
| Auth | `/api/v1/auth` |
| Users | `/api/v1/users` |
| Buildings | `/api/v1/buildings` |
| Devices | `/api/v1/devices` |
| Health | `/api/v1/health` |
| Energy | `/api/v1/energy` |
| Maintenance | `/api/v1/maintenance` |
