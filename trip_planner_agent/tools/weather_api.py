"""Weather API tools using Open-Meteo for real weather data."""

import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from google.adk.tools import ToolContext

# Configure logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def get_current_date(tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Get the current date and time information.
    This tool provides the agent with today's date to use as a reference point.

    Args:
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with current date information in various formats
    """
    logger.info("Getting current date and time")
    now = datetime.now()

    logger.debug(
        f"Current date retrieved: {now.strftime('%Y-%m-%d %H:%M:%S')}")

    return {
        "status": "success",
        "date": now.strftime("%Y-%m-%d"),
        "date_display": now.strftime("%A, %B %d, %Y"),
        "day_of_week": now.strftime("%A"),
        "time": now.strftime("%H:%M:%S"),
        "year": now.year,
        "month": now.month,
        "day": now.day,
        "iso_format": now.isoformat(),
        "message": f"Current date and time: {now.strftime('%A, %B %d, %Y at %H:%M:%S')}"
    }


def get_city_coordinates(city_name: str) -> Optional[Dict[str, Any]]:
    """
    Get latitude and longitude for a city using Open-Meteo Geocoding API.

    Args:
        city_name: Name of the city

    Returns:
        Dictionary with latitude, longitude, and city info, or None if not found
    """
    logger.info(f"Fetching coordinates for city: {city_name}")
    geocoding_url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": city_name,
        "count": 1,  # Get only the first (best) match
        "language": "en",
        "format": "json"
    }

    try:
        response = requests.get(geocoding_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if "results" in data and len(data["results"]) > 0:
            result = data["results"][0]
            coords = {
                "name": result.get("name"),
                "country": result.get("country"),
                "latitude": result.get("latitude"),
                "longitude": result.get("longitude"),
                "timezone": result.get("timezone", "GMT")
            }
            logger.info(
                f"Coordinates found for {city_name}: {coords['name']}, {coords['country']} ({coords['latitude']}, {coords['longitude']})")
            return coords
        else:
            logger.warning(f"No geocoding results found for city: {city_name}")
    except Exception as e:
        logger.error(
            f"Error getting coordinates for {city_name}: {e}", exc_info=True)

    return None


def get_city_weather(city_name: str, date: str, tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Get weather forecast for a specific city and date using Open-Meteo API.

    Args:
        city_name: Name of the city
        date: Date string in YYYY-MM-DD format
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with weather data including temperature, conditions, etc.
    """
    logger.info(f"Fetching weather for {city_name} on {date}")

    # Validate date is within forecast range (Open-Meteo supports ~16 days)
    try:
        request_date = datetime.strptime(date, "%Y-%m-%d")
        today = datetime.now()
        max_forecast_date = today + timedelta(days=16)
        
        if request_date > max_forecast_date:
            error_msg = f"Date {date} is too far in the future. Weather forecasts are only available up to {max_forecast_date.strftime('%Y-%m-%d')} (16 days from today)."
            logger.warning(error_msg)
            return {
                "status": "error",
                "message": error_msg,
                "city": city_name,
                "date": date,
                "max_forecast_date": max_forecast_date.strftime("%Y-%m-%d")
            }
    except ValueError as e:
        logger.error(f"Invalid date format: {date}")
        return {
            "status": "error",
            "message": f"Invalid date format: {date}. Expected YYYY-MM-DD",
            "city": city_name,
            "date": date
        }

    # Get city coordinates
    location = get_city_coordinates(city_name)

    if not location:
        logger.error(f"City not found: {city_name}")
        return {
            "status": "error",
            "message": f"Could not find city: {city_name}",
            "city": city_name,
            "date": date
        }

    # Get weather data from Open-Meteo
    weather_url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_sum,wind_speed_10m_max",
        "timezone": location["timezone"],
        "start_date": date,
        "end_date": date
    }

    try:
        logger.debug(
            f"Calling Open-Meteo API for {city_name} with params: {params}")
        response = requests.get(weather_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        logger.debug(f"Weather API response received for {city_name}")

        if "daily" in data and len(data["daily"]["time"]) > 0:
            # WMO Weather codes interpretation
            weather_codes = {
                0: "Clear sky",
                1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
                45: "Fog", 48: "Depositing rime fog",
                51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
                61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
                71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
                80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
                95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
            }

            weather_code = data["daily"]["weather_code"][0]
            temp_max = data["daily"]["temperature_2m_max"][0]
            temp_min = data["daily"]["temperature_2m_min"][0]

            weather_data = {
                "city": location["name"],
                "country": location["country"],
                "date": date,
                "temperature": {
                    "max": temp_max,
                    "min": temp_min,
                    "unit": "celsius"
                },
                "weather_code": weather_code,
                "conditions": weather_codes.get(weather_code, "Unknown"),
                "precipitation": data["daily"]["precipitation_sum"][0],
                "wind_speed": data["daily"]["wind_speed_10m_max"][0],
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "suitable": temp_max <= 30  # Default threshold
            }

            if tool_context:
                if "weather_checks" not in tool_context.state:
                    tool_context.state["weather_checks"] = []
                tool_context.state["weather_checks"].append(weather_data)

            logger.info(
                f"Weather data retrieved successfully for {city_name} on {date}: {temp_max}°C max, {weather_data['conditions']}")

            return {
                "status": "success",
                "weather": weather_data
            }
    except requests.exceptions.HTTPError as e:
        error_msg = str(e)
        if "400" in error_msg and "start_date" in error_msg:
            error_msg = f"Date {date} is outside the available forecast range. Weather forecasts are limited to approximately 16 days from today."
        logger.error(
            f"HTTP error getting weather data for {city_name} on {date}: {error_msg}", exc_info=True)
        return {
            "status": "error",
            "message": error_msg,
            "city": city_name,
            "date": date
        }
    except Exception as e:
        logger.error(
            f"Error getting weather data for {city_name} on {date}: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "message": f"Failed to get weather data: {str(e)}",
            "city": city_name,
            "date": date
        }

    return {
        "status": "error",
        "message": "No weather data available for the specified date",
        "city": city_name,
        "date": date
    }


def get_weekend_dates(weeks_ahead: int, tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Generate list of weekend dates (Saturdays) for the next N weeks.

    Args:
        weeks_ahead: Number of weeks to look ahead
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with status and list of weekend dates
    """
    try:
        today = datetime.now()
        # Find next Saturday
        days_until_saturday = (5 - today.weekday()) % 7
        if days_until_saturday == 0 and today.hour > 12:  # If it's Saturday afternoon, start next week
            days_until_saturday = 7

        next_saturday = today + timedelta(days=days_until_saturday)

        weekends = []
        for week in range(weeks_ahead):
            weekend_date = next_saturday + timedelta(weeks=week)
            weekends.append({
                "date": weekend_date.strftime("%Y-%m-%d"),
                "display": weekend_date.strftime("%B %d, %Y")
            })

        if tool_context:
            tool_context.state["upcoming_weekends"] = weekends

        return {
            "status": "success",
            "weekends": weekends,
            "count": len(weekends)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to generate weekend dates: {str(e)}"
        }


def find_suitable_weekend(city_name: str, max_temp: int, weeks_to_check: int,
                          tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Find the first weekend where a city's maximum temperature is at or below the threshold.

    Args:
        city_name: Name of the destination city
        max_temp: Maximum acceptable temperature in Celsius
        weeks_to_check: Number of weeks to search
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with suitable weekend information
    """
    try:
        # Get weekend dates
        weekends_result = get_weekend_dates(weeks_to_check, tool_context)
        if weekends_result["status"] != "success":
            return weekends_result

        weekends = weekends_result["weekends"]

        # Check each weekend for suitable weather
        for weekend in weekends:
            weather_result = get_city_weather(
                city_name, weekend["date"], tool_context)

            if weather_result["status"] != "success":
                # If there's an error finding the city, return immediately
                if "Could not find city" in weather_result.get("message", ""):
                    return weather_result
                # Otherwise, skip this date and try next
                continue

            weather = weather_result["weather"]
            if weather["temperature"]["max"] <= max_temp:
                result = {
                    "status": "success",
                    "found": True,
                    "weekend": weekend,
                    "weather": weather,
                    "message": f"Found suitable weekend on {weekend['display']} in {weather['city']}, {weather['country']} with max temp {weather['temperature']['max']}°C ({weather['conditions']})"
                }

                if tool_context:
                    tool_context.state["selected_weekend"] = weekend
                    tool_context.state["weather_forecast"] = weather
                    tool_context.state["destination_city"] = city_name

                return result

        return {
            "status": "success",
            "found": False,
            "message": f"No weekends found in {city_name} for the next {weeks_to_check} weeks with max temp <= {max_temp}°C"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to find suitable weekend: {str(e)}"
        }
