import requests
import pandas as pd
import matplotlib.pyplot as plt
from io import BytesIO
import base64
from datetime import datetime, timedelta
from typing import Dict,Tuple, Any, List

OPEN_METEO_URL = "https://api.open-meteo.com/v1/meteoswiss"

def fetch_open_meteo_data(lat: float, lon: float) -> Dict[str, Any]:
    """Fetches past 48 hours of weather data from Open-Meteo."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=2)
    
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relative_humidity_2m",
        "timezone": "auto",
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d")
    }
    
    response = requests.get(OPEN_METEO_URL, params=params)
    response.raise_for_status()
    return response.json()

def process_and_prepare_for_db(data: Dict[str, Any]) -> List[Tuple[str, float, float]]:
    """Converts API JSON to a list of tuples for DB insertion."""
    hourly_data = data.get('hourly', {})
    timestamps = hourly_data.get('time', [])
    temperatures = hourly_data.get('temperature_2m', [])
    humidities = hourly_data.get('relative_humidity_2m', [])
    
    # Zip the data and filter out any None values if the arrays are not perfectly aligned
    db_records = [
        (ts, temp, humid)
        for ts, temp, humid in zip(timestamps, temperatures, humidities)
        if temp is not None and humid is not None
    ]
    return db_records

def generate_weather_chart(data: List[Dict]) -> str:
    """Generates a Matplotlib line chart and returns it as a Base64 encoded string."""
    if not data:
        return ""

    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Set up the plot
    fig, ax1 = plt.subplots(figsize=(10, 6))
    
    # Temperature (Primary Axis)
    color = 'tab:red'
    ax1.set_xlabel('Time (Hourly)')
    ax1.set_ylabel('Temperature (°C)', color=color)
    ax1.plot(df['timestamp'], df['temperature_2m'], color=color, label='Temperature')
    ax1.tick_params(axis='y', labelcolor=color)
    ax1.tick_params(axis='x', rotation=45)

    # Humidity (Secondary Axis)
    ax2 = ax1.twinx()  
    color = 'tab:blue'
    ax2.set_ylabel('Humidity (%)', color=color)
    ax2.plot(df['timestamp'], df['relative_humidity_2m'], color=color, linestyle='--', label='Humidity')
    ax2.tick_params(axis='y', labelcolor=color)
    
    # Title and Layout
    plt.title('48-Hour Temperature and Humidity Trend')
    fig.tight_layout()
    
    # Save chart to a byte buffer
    buf = BytesIO()
    plt.savefig(buf, format='png')
    plt.close(fig)
    
    # Encode to Base64
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def generate_pdf_html(location: str, date_range: str, chart_base64: str) -> str:
    """Generates HTML content for the PDF report."""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Weather Report</title>
        <style>
            body {{ font-family: sans-serif; padding: 20px; }}
            h1 {{ color: #333; border-bottom: 2px solid #ccc; padding-bottom: 10px; }}
            .metadata p {{ margin: 5px 0; font-size: 0.9em; }}
            .chart-container {{ margin-top: 30px; text-align: center; }}
            img {{ max-width: 100%; height: auto; border: 1px solid #eee; }}
        </style>
    </head>
    <body>
        <h1>Weather Time-Series Report</h1>
        <div class="metadata">
            <p><strong>Location:</strong> {location}</p>
            <p><strong>Date Range:</strong> {date_range}</p>
            <p><strong>Generated On:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="chart-container">
            <h2>Temperature & Humidity Chart</h2>
            <img src="data:image/png;base64,{chart_base64}" alt="Weather Chart">
        </div>

    </body>
    </html>
    """
    return html