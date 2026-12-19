# QuantumEstate Smart Building

Smart building MVP with a Flask backend for energy management and Maryland neighborhood microgrid power sharing.

## Backend

The API follows the existing Flask layout in `main.py`:

- Models: `src/models/` (`energy.py`, `building.py`, `device.py`, `neighborhood.py`)
- Routes: `src/routes/` under `/api/v1`
- Maryland rates and dispatch: `src/services/`

```bash
pip install -r requirements.txt
python main.py
pytest
```

Default admin: `admin@quantumestate.com` / `admin123`

### Maryland neighborhood endpoints

All neighborhood routes require a JWT from `POST /api/v1/auth/login`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/neighborhood` | Host building, Bethesda nodes, assets, policy |
| GET | `/api/v1/neighborhood/status` | Live generation, load, export, island state |
| GET | `/api/v1/neighborhood/rates` | Pepco/BGE/Delmarva/Potomac Edison/SMECO modeled rates |
| GET/PUT | `/api/v1/neighborhood/policy` | Dispatch, export, peak-shave, reserve policy |
| POST | `/api/v1/neighborhood/dispatch` | Single-interval dispatch |
| POST | `/api/v1/neighborhood/simulate` | Hourly load, peak, or outage scenario |
| GET | `/api/v1/neighborhood/savings` | Community savings vs all-grid baseline |
| POST | `/api/v1/neighborhood/outage` | Enter or exit utility outage / island mode |

Modeled Maryland rules include COMAR 20.50.10 net-excess credits at the commodity rate, SB 143 indefinite accrual, community solar credits, and utility time-of-use periods. Rates are planning values, not a live tariff filing.
