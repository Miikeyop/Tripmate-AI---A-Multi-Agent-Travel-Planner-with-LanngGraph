
import os
import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("weather")

API_KEY = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org"


@mcp.tool()
async def getweatherdata(
    city: str,
    units: str = "c",
    lang: str = "en"
) -> dict:
    """Get current weather and five-day forecast."""

    if not API_KEY:
        return {
            "error": "OpenWeather API key is missing."
        }

    params = {
        "q": city,
        "appid": API_KEY,
        "units": "imperial" if units in ["f", "imperial"] else "metric",
        "lang": lang
    }

    try:
        async with httpx.AsyncClient(timeout=20) as client:

            # Current weather
            current = await client.get(
                f"{BASE_URL}/data/2.5/weather",
                params=params
            )

            current.raise_for_status()
            data = current.json()

            result = {
                "city": data["name"],
                "country": data["sys"]["country"],
                "temperature": data["main"]["temp"],
                "temperature_unit": (
                    "F" if params["units"] == "imperial"
                    else "C"
                ),
                "feels_like": data["main"]["feels_like"],
                "humidity": data["main"]["humidity"],
                "condition": data["weather"][0]["description"],
                "wind_speed": data["wind"]["speed"],
                "forecast": []
            }

            # Five-day forecast
            forecast = await client.get(
                f"{BASE_URL}/data/2.5/forecast",
                params=params
            )

            if forecast.status_code != 200:
                result["forecast_error"] = (
                    f"Forecast unavailable: HTTP "
                    f"{forecast.status_code}"
                )
                return result

            forecast_data = forecast.json()

            for item in forecast_data["list"][::8]:
                result["forecast"].append({
                    "date_time_utc": item["dt_txt"],
                    "temperature": item["main"]["temp"],
                    "humidity": item["main"]["humidity"],
                    "condition": item["weather"][0]["description"],
                    "wind_speed": item["wind"]["speed"],
                    "rain_probability": item.get("pop", 0) * 100
                })

            return result

    except httpx.HTTPStatusError as error:
        return {
            "error": "Weather API request failed.",
            "status_code": error.response.status_code
        }

    except httpx.RequestError:
        return {
            "error": "Unable to connect to weather API."
        }


if __name__ == "__main__":
    mcp.run(transport="stdio")
