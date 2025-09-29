import requests
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
import pandas as pd
from weasyprint import HTML
from datetime import datetime, timedelta
import io

from .db import insert_weather_data, fetch_last_48_hours, DB_FILE, create_db_table
from .utils import fetch_open_meteo_data, process_and_prepare_for_db, \
                   generate_weather_chart, generate_pdf_html

router = APIRouter()

# Ensure DB table exists on app startup
create_db_table()

@router.get("/weather-report")
async def get_weather_report(
    lat: float = Query(47.37, description="Latitude (e.g., 47.37 for Zurich)"),
    lon: float = Query(8.55, description="Longitude (e.g., 8.55 for Zurich)")
):
    """
    Fetch 48 hours of weather data, process it, and store it in the SQLite DB.
    """
    try:
        api_data = fetch_open_meteo_data(lat, lon)
        if not isinstance(api_data, list) or len(api_data) == 0:
            raise HTTPException(status_code=404, detail="No data returned from Open-Meteo API.")

        total_records = 0

        for location_data in api_data:
            try:
                db_records = process_and_prepare_for_db(location_data)
                if db_records:
                    insert_weather_data(db_records, DB_FILE)
                    total_records += len(db_records)
            except Exception as e:
                print(f"Error processing location {location_data.get('latitude')}, {location_data.get('longitude')}: {e}")

        if total_records == 0:
            return {"message": "Data fetched but no hourly data available to store.", "count": 0}

        return {
            "message": "Weather data fetched and stored successfully.",
            "latitude": lat,
            "longitude": lon,
            "count": total_records
        }

    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Error fetching data from Open-Meteo: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")


@router.get("/export/excel", response_class=Response)
async def export_excel():
    data = fetch_last_48_hours(DB_FILE)
    if not data:
        raise HTTPException(status_code=404, detail="No weather data found for the last 48 hours.")

    df = pd.DataFrame(data)
    df.columns = ['timestamp', 'temperature_2m', 'relative_humidity_2m']

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='Weather Data', index=False)
    output.seek(0)

    return Response(
        content=output.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=weather_data.xlsx"}
    )


@router.get("/export/pdf", response_class=Response)
async def export_pdf():
    data = fetch_last_48_hours(DB_FILE)
    if not data:
        raise HTTPException(status_code=404, detail="No weather data found for the last 48 hours.")

    chart_base64 = generate_weather_chart(data)
    start_time = datetime.now() - timedelta(hours=48)
    end_time = datetime.now()
    date_range = f"{start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}"
    location = "Fetched Coordinates (approximate)"

    html_content = generate_pdf_html(location, date_range, chart_base64)
    pdf_bytes = HTML(string=html_content).write_pdf()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=weather_report.pdf"}
    )
