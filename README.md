# Weather Service - Take Home Assignment

## Overview
A small FastAPI backend that:
- Fetches 48 hours (past 2 days) of hourly temperature and relative humidity from Open-Meteo.
- Stores the time-series data in a SQLite DB.
- Exposes endpoints to export the last 48 hours as Excel and to generate a PDF report with a chart.

## Endpoints
- `GET /api/weather-report?lat={lat}&lon={lon}`  
  Fetches data from Open-Meteo and stores it in `weather_data` table.

- `GET /api/export/excel`  
  Downloads an Excel file (`weather_data.xlsx`) containing the last 48 hours: `timestamp | temperature_2m | relative_humidity_2m`.

- `GET /api/export/pdf`  
  Downloads a PDF report with title, metadata (location & date range), and a line chart (temperature & humidity vs time).

## Run locally
1. Create & activate venv:
```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate