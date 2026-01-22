"""Hotel search API tool using SerpAPI for real hotel data."""

import os
import json
import logging
import requests
from typing import Dict, Any, List
from google.adk.tools import ToolContext
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def get_serpapi_key() -> str:
    """Get SerpAPI key from environment variables."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        logger.error("SERPAPI_API_KEY environment variable not found")
        raise ValueError(
            "SERPAPI_API_KEY environment variable is required. Get it from https://serpapi.com/")
    logger.debug("SerpAPI key retrieved successfully")
    return api_key


def search_hotels(city: str, check_in_date: str, check_out_date: str,
                  adults: int, tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Search for hotels using SerpAPI Google Hotels.

    Args:
        city: Destination city (e.g., "Mumbai" or "Bali")
        check_in_date: Check-in date in YYYY-MM-DD format
        check_out_date: Check-out date in YYYY-MM-DD format
        adults: Number of adult guests
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with available hotels, prices, and ratings
    """
    logger.info(
        f"Searching hotels in {city} for {check_in_date} to {check_out_date} for {adults} adult(s)")

    try:
        api_key = get_serpapi_key()

        # SerpAPI Google Hotels parameters
        params = {
            "engine": "google_hotels",
            "q": city,
            "check_in_date": check_in_date,
            "check_out_date": check_out_date,
            "adults": adults,
            "currency": "USD",
            "gl": "us",
            "hl": "en",
            "api_key": api_key
        }

        logger.debug(f"Calling SerpAPI Google Hotels with params: {params}")
        response = requests.get("https://serpapi.com/search", params=params)
        data = response.json()
        logger.debug(f"SerpAPI hotel response received for {city}")

        # Check for API errors
        if data.get("search_metadata", {}).get("status") != "Success":
            error_msg = data.get("error", "Unknown error from SerpAPI")
            logger.error(f"SerpAPI hotel search error: {error_msg}")
            print(f"SerpAPI Error: {error_msg}")
            return {
                "status": "error",
                "message": f"SerpAPI Error: {error_msg}",
                "city": city,
                "check_in": check_in_date,
                "check_out": check_out_date,
                "source": "serpapi_error"
            }

        # Extract hotels from response
        # SerpAPI returns hotels in two arrays:
        # 1. "brands" - Quick hotel listings (basic info)
        # 2. "properties" - Detailed listings (full details)
        brands = data.get("brands", [])
        properties = data.get("properties", [])

        hotels = []
        nights = _calculate_nights(check_in_date, check_out_date)

        # Process brands (quick listings) - these are usually paid placements
        for brand_data in brands[:20]:
            try:
                # Extract price from brands
                price_str = brand_data.get("price", "0")
                # Parse price string (e.g., "$70" -> 70)
                price_usd = float(price_str.replace(
                    "$", "").replace(",", "")) if price_str else 0

                # SKIP hotels with no price data (typically loyalty programs, not actual hotels)
                if price_usd <= 0:
                    continue

                # Calculate total rate
                total_rate = price_usd * nights

                # Convert to INR (1 USD = 83 INR)
                rate_per_night_inr = price_usd * 83
                total_rate_inr = total_rate * 83

                hotel_info = {
                    "hotel_id": brand_data.get("property_token", brand_data.get("id", "")),
                    "name": brand_data.get("name", "Unknown Hotel"),
                    "rating": brand_data.get("overall_rating", "N/A"),
                    "reviews": brand_data.get("reviews", 0),
                    "city": city,
                    "type": "hotel",
                    "price_per_night": round(rate_per_night_inr, 2),
                    "price_total": round(total_rate_inr, 2),
                    "original_price_per_night": price_usd,
                    "original_currency": "USD",
                    "currency": "INR",
                    "check_in": check_in_date,
                    "check_out": check_out_date,
                    "check_in_time": brand_data.get("check_in_time", ""),
                    "check_out_time": brand_data.get("check_out_time", ""),
                    "guests": adults,
                    "amenities": brand_data.get("amenities", []),
                    "gps_coordinates": brand_data.get("gps_coordinates", {}),
                    "free_cancellation": brand_data.get("free_cancellation", False),
                    "hotel_class": 0,
                    "link": brand_data.get("link", ""),
                }
                hotels.append(hotel_info)
            except Exception as e:
                logger.warning(f"Error parsing brand hotel: {str(e)}")
                print(f"Error parsing brand hotel: {str(e)}")
                continue

        # Process properties (detailed listings) - vacation rentals and other properties
        for property_data in properties[:20]:
            try:
                # Extract rate per night (in USD)
                rate_info = property_data.get("rate_per_night", {})
                rate_per_night_usd = rate_info.get("extracted_lowest", 0)

                # SKIP properties with no price data
                if rate_per_night_usd <= 0:
                    continue

                # Calculate total rate
                total_rate = rate_per_night_usd * nights

                # Convert to INR (1 USD = 83 INR)
                rate_per_night_inr = rate_per_night_usd * 83
                total_rate_inr = total_rate * 83

                hotel_info = {
                    "hotel_id": property_data.get("property_token", ""),
                    "name": property_data.get("name", "Unknown Hotel"),
                    "rating": property_data.get("overall_rating", "N/A"),
                    "reviews": property_data.get("reviews", 0),
                    "city": city,
                    "type": property_data.get("type", "property"),
                    "price_per_night": round(rate_per_night_inr, 2),
                    "price_total": round(total_rate_inr, 2),
                    "original_price_per_night": rate_per_night_usd,
                    "original_currency": "USD",
                    "currency": "INR",
                    "check_in": check_in_date,
                    "check_out": check_out_date,
                    "check_in_time": property_data.get("check_in_time", ""),
                    "check_out_time": property_data.get("check_out_time", ""),
                    "guests": adults,
                    "amenities": property_data.get("amenities", []),
                    "gps_coordinates": property_data.get("gps_coordinates", {}),
                    "free_cancellation": property_data.get("free_cancellation", False),
                    "hotel_class": property_data.get("extracted_hotel_class", 0),
                    "link": property_data.get("link", ""),
                }
                hotels.append(hotel_info)
            except Exception as e:
                print(f"Error parsing property: {str(e)}")
                continue

        if not hotels:
            return {
                "status": "success",
                "message": f"No hotels found in {city} for selected dates",
                "city": city,
                "check_in": check_in_date,
                "check_out": check_out_date,
                "total_hotels": 0,
                "all_hotels": [],
                "by_category": {
                    "budget": [],
                    "mid_range": [],
                    "luxury": []
                },
                "source": "serpapi_google_hotels"
            }

        # Sort by price
        hotels.sort(key=lambda x: x["price_total"])

        # Categorize hotels by price per night
        budget = [h for h in hotels if h['price_per_night']
                  < 3000]  # < 3000 INR/night
        mid_range = [h for h in hotels if 3000 <=
                     h['price_per_night'] < 7000]  # 3000-7000 INR/night
        luxury = [h for h in hotels if h['price_per_night']
                  >= 7000]  # >= 7000 INR/night

        logger.info(
            f"Found {len(hotels)} hotels in {city}: {len(budget)} budget, {len(mid_range)} mid-range, {len(luxury)} luxury")

        result = {
            "status": "success",
            "city": city,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "nights": nights,
            "guests": adults,
            "total_hotels": len(hotels),
            "all_hotels": hotels,  # ALL HOTELS - Agent should present all of these
            "by_category": {
                "budget": budget,  # Present ALL budget hotels
                "budget_count": len(budget),
                "mid_range": mid_range,  # Present ALL mid-range hotels
                "mid_range_count": len(mid_range),
                "luxury": luxury,  # Present ALL luxury hotels
                "luxury_count": len(luxury)
            },
            "source": "serpapi_google_hotels"
        }

        if tool_context:
            tool_context.state["hotel_search"] = result
            if hotels:
                tool_context.state["cheapest_hotel"] = hotels[0]

        return result

    except requests.exceptions.RequestException as e:
        return {
            "status": "error",
            "message": f"Request error: {str(e)}",
            "city": city,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "source": "serpapi_error"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Unexpected error: {str(e)}",
            "city": city,
            "source": "serpapi_error"
        }


def _calculate_nights(check_in: str, check_out: str) -> int:
    """Calculate number of nights between check-in and check-out."""
    from datetime import datetime

    try:
        in_date = datetime.strptime(check_in, "%Y-%m-%d")
        out_date = datetime.strptime(check_out, "%Y-%m-%d")
        return max(1, (out_date - in_date).days)
    except:
        return 1


def recommend_hotels_by_budget(city: str, check_in_date: str, check_out_date: str,
                               max_budget_per_night: int, adults: int,
                               tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Recommend hotels that fit within a specific budget per night.

    Args:
        city: Destination city
        check_in_date: Check-in date in YYYY-MM-DD format
        check_out_date: Check-out date in YYYY-MM-DD format
        max_budget_per_night: Maximum budget per night in INR
        adults: Number of adult guests
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with hotels within budget
    """
    try:
        # First search all hotels
        search_result = search_hotels(
            city, check_in_date, check_out_date, adults, tool_context)

        if search_result["status"] != "success":
            return search_result

        # Filter by budget
        all_hotels = search_result.get("all_hotels", [])
        within_budget = [
            h for h in all_hotels if h["price_per_night"] <= max_budget_per_night]
        over_budget = [
            h for h in all_hotels if h["price_per_night"] > max_budget_per_night]

        result = {
            "status": "success",
            "city": city,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "max_budget_per_night": max_budget_per_night,
            "currency": "INR",
            "within_budget": within_budget[:10],  # Top 10 within budget
            "count_within_budget": len(within_budget),
            "count_over_budget": len(over_budget),
            "cheapest_option": within_budget[0] if within_budget else None,
            "source": search_result.get("source", "serpapi_google_hotels")
        }

        if tool_context:
            tool_context.state["hotel_recommendations"] = result

        return result

    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to recommend hotels by budget: {str(e)}"
        }
