# Sample fixtures

Offline FRED-shaped payloads used to build a sample DuckDB database without calling the live API.

| Fixture | Series | Engineered checks |
|---------|--------|-------------------|
| `fred/FRED_CPIAUCSL.json` | CPI (monthly) | Missing value, abnormal jump, frequency gap |
| `fred/FRED_UNRATE.json` | Unemployment rate (monthly) | Clean baseline |
| `fred/FRED_FEDFUNDS.json` | Federal funds rate (monthly) | Frequency gap |
| `fred/FRED_DGS10.json` | 10-year Treasury (daily) | Missing value, weekend gap |

Build the sample database:

```bash
exo-registry build-sample
# or: python scripts/build_sample_db.py
```

Default output: `db/exo_registry_sample.duckdb` (override with `EXO_SAMPLE_DB_PATH`).
