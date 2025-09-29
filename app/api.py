from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
import pandas as pd
from weasyprint import HTML
from datetime import datetime, timedelta
import io

from .db import insert_weather_data, fetch_last_48_hours, DB_FILE
from .utils import fetch_open_meteo_data, process_and_prepare_for_db, \
                   generate_weather_chart, generate_pdf_html

router = APIRouter()

@router.get("/weather-report")
async def get_weather_report(
    lat: float = Query(47.37, description="Latitude for the location (e.g., 47.37 for Zurich)"),
    lon: float = Query(8.55, description="Longitude for the location (e.g., 8.55 for Zurich)")
):
    """
    Fetches 48 hours of weather data, processes it, and stores it in the SQLite DB.
    """
    try:
        # 1. Fetch Data
        api_data = fetch_open_meteo_data(lat, lon)
        
        # 2. Process Data for DB
        db_records = process_and_prepare_for_db(api_data)
        
        if not db_records:
            return {"message": "Data fetched successfully, but no hourly data was available to store.", "count": 0}

        # 3. Store Results in DB
        insert_weather_data(DB_FILE, db_records)
        
        return {
            "message": "Weather data fetched and stored successfully.",
            "latitude": lat,
            "longitude": lon,
            "count": len(db_records)
        }
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Error fetching data from Open-Meteo: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")

@router.get("/export/excel", response_class=Response)
async def export_excel():
    """
    Returns the last 48 hours of stored data as an Excel file (.xlsx).
    """
    data = fetch_last_48_hours(DB_FILE)
    
    if not data:
        raise HTTPException(status_code=404, detail="No weather data found for the last 48 hours.")
    
    # Convert data to a Pandas DataFrame
    df = pd.DataFrame(data)
    df.columns = ['timestamp', 'temperature_2m', 'relative_humidity_2m']
    
    # Create an in-memory byte buffer
    output = io.BytesIO()
    
    # Write DataFrame to Excel in the buffer
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df.to_excel(writer, sheet_name='Weather Data', index=False)
    
    # Move buffer cursor to the start
    output.seek(0)
    
    # Return the response
    return Response(
        content=output.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=weather_data.xlsx"}
    )

@router.get("/export/pdf", response_class=Response)
async def export_pdf():
    """
    Generates and returns a PDF report with a chart of the last 48 hours of data.
    """
    data = fetch_last_48_hours(DB_FILE)
    
    if not data:
        raise HTTPException(status_code=404, detail="No weather data found for the last 48 hours.")

    # 1. Generate Chart Image
    chart_base64 = generate_weather_chart(data)
    
    # 2. Prepare Metadata
    start_time = datetime.now() - timedelta(hours=48)
    end_time = datetime.now()
    date_range = f"{start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}"
    location = "Fetched Coordinates (Data is approximate)" # Cannot reliably determine city from API response
    
    # 3. Generate HTML
    html_content = generate_pdf_html(location, date_range, chart_base64)
    
    # 4. Generate PDF using WeasyPrint
    pdf_bytes = HTML(string=html_content).write_pdf()
    
    # 5. Return the response
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=weather_report.pdf"}
    )