"""Hotel search API tool using Amadeus for real hotel data."""

import os
from typing import Dict, Any, List
from google.adk.tools import ToolContext
from amadeus import Client, ResponseError


def get_amadeus_client() -> Client:
    """Initialize and return Amadeus API client."""
    api_key = os.getenv("AMADEUS_API_KEY")
    api_secret = os.getenv("AMADEUS_API_SECRET")

    if not api_key or not api_secret:
        raise ValueError(
            "AMADEUS_API_KEY and AMADEUS_API_SECRET environment variables required")

    return Client(
        client_id=api_key,
        client_secret=api_secret,
        hostname='test'
    )


def convert_city_to_iata(city: str) -> str:
    """Convert city name to IATA airport code for hotel search."""
    city_to_code = {
        "chennai": "MAA",
        "mumbai": "BOM",
        "delhi": "DEL",
        "bangalore": "BLR",
        "bengaluru": "BLR",
        "kolkata": "CCU",
        "hyderabad": "HYD",
        "pune": "PNQ",
        "ahmedabad": "AMD",
        "goa": "GOI",
        "jaipur": "JAI",
        "kochi": "COK",
        "new york": "NYC",
        "london": "LON",
        "paris": "PAR",
        "dubai": "DXB",
        "singapore": "SIN",
        "bangkok": "BKK",
        "tokyo": "TYO",
        "sydney": "SYD",
        "trichy": "TRZ",
        "tiruchirappalli": "TRZ"
    }

    city_lower = city.lower().strip()
    return city_to_code.get(city_lower, city.upper())


def get_city_coordinates(city: str) -> tuple:
    """Get latitude and longitude for a city."""
    city_coords = {
        "chennai": (13.0827, 80.2707),
        "mumbai": (19.0760, 72.8777),
        "delhi": (28.7041, 77.1025),
        "bangalore": (12.9716, 77.5946),
        "bengaluru": (12.9716, 77.5946),
        "kolkata": (22.5726, 88.3639),
        "hyderabad": (17.3850, 78.4867),
        "pune": (18.5204, 73.8567),
        "ahmedabad": (23.0225, 72.5714),
        "goa": (15.2993, 74.1240),
        "jaipur": (26.9124, 75.7873),
        "kochi": (9.9312, 76.2673),
        "new york": (40.7128, -74.0060),
        "london": (51.5074, -0.1278),
        "paris": (48.8566, 2.3522),
        "dubai": (25.2048, 55.2708),
        "singapore": (1.3521, 103.8198),
        "bangkok": (13.7563, 100.5018),
        "tokyo": (35.6762, 139.6503),
        "sydney": (-33.8688, 151.2093),
        "trichy": (10.7905, 78.7047),
        "tiruchirappalli": (10.7905, 78.7047)
    }

    city_lower = city.lower().strip()
    return city_coords.get(city_lower, (19.0760, 72.8777))  # Default to Mumbai


def search_hotels(city: str, check_in_date: str, check_out_date: str,
                  adults: int, tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Search for hotels using Amadeus API.

    Args:
        city: Destination city (e.g., "Mumbai" or "BOM")
        check_in_date: Check-in date in YYYY-MM-DD format
        check_out_date: Check-out date in YYYY-MM-DD format
        adults: Number of adult guests
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with available hotels, prices, and ratings
    """
    try:
        city_code = convert_city_to_iata(city)
        amadeus = get_amadeus_client()

        # Step 1: Search for hotels by geocode (more reliable than by_city)
        latitude, longitude = get_city_coordinates(city)

        hotels_by_geocode = amadeus.reference_data.locations.hotels.by_geocode.get(
            latitude=latitude,
            longitude=longitude,
            radius=50,
            radiusUnit='KM'
        )

        if not hotels_by_geocode.data:
            print(f"No hotels found in {city}")
            return {
                "status": "error",
                "message": f"No hotels found in {city} by geocode search",
                "city": city,
                "coordinates": f"{latitude}, {longitude}",
                "source": "amadeus_api"
            }

        # Get hotel IDs (try more hotels to increase chances of finding offers)
        hotel_ids = [hotel['hotelId'] for hotel in hotels_by_geocode.data[:30]]

        # Step 2: Get offers for these hotels
        response = amadeus.shopping.hotel_offers_search.get(
            hotelIds=','.join(hotel_ids),
            checkInDate=check_in_date,
            checkOutDate=check_out_date,
            adults=adults,
            bestRateOnly=True
        )

        # Check if we have any data
        if not response or not response.data:
            print(f"No hotel offers available for {city} on these dates")
            return {
                "status": "success",
                "message": f"Hotels found in {city} but no offers available for selected dates",
                "city": city,
                "city_code": city_code,
                "check_in": check_in_date,
                "check_out": check_out_date,
                "total_hotels": 0,
                "all_hotels": [],
                "source": "amadeus_api"
            }

        hotels = []
        for offer in response.data:  # Get all available hotels
            hotel = offer.get('hotel', {})
            offers_list = offer.get('offers', [])

            if not offers_list:
                continue

            best_offer = offers_list[0]  # First offer is usually the best rate

            # Get price information
            price_info = best_offer.get('price', {})
            total_price = float(price_info.get('total', 0))
            currency = price_info.get('currency', 'EUR')

            # Convert to INR
            if currency == 'USD':
                price_inr = total_price * 83
            elif currency == 'EUR':
                price_inr = total_price * 90
            else:
                price_inr = total_price

            # Calculate per night price
            room = best_offer.get('room', {})

            hotel_info = {
                "hotel_id": hotel.get('hotelId'),
                "name": hotel.get('name', 'Unknown Hotel'),
                "rating": hotel.get('rating', 'N/A'),
                "city_code": city_code,
                "latitude": hotel.get('latitude'),
                "longitude": hotel.get('longitude'),
                "address": hotel.get('address', {}),
                "price_total": round(price_inr, 2),
                "price_per_night": round(price_inr / max(1, _calculate_nights(check_in_date, check_out_date)), 2),
                "currency": "INR",
                "original_price": total_price,
                "original_currency": currency,
                "room_type": room.get('typeEstimated', {}).get('category', 'Standard'),
                "beds": room.get('typeEstimated', {}).get('beds', 1),
                "check_in": check_in_date,
                "check_out": check_out_date,
                "guests": adults
            }
            hotels.append(hotel_info)

        # Sort by price
        hotels.sort(key=lambda x: x["price_total"])

        # Categorize hotels
        budget = [h for h in hotels if h['price_per_night'] < 3000]
        mid_range = [h for h in hotels if 3000 <= h['price_per_night'] < 7000]
        luxury = [h for h in hotels if h['price_per_night'] >= 7000]

        result = {
            "status": "success",
            "city": city,
            "city_code": city_code,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "nights": _calculate_nights(check_in_date, check_out_date),
            "guests": adults,
            "total_hotels": len(hotels),
            "all_hotels": hotels,
            "by_category": {
                "budget": budget[:5],
                "mid_range": mid_range[:5],
                "luxury": luxury[:5]
            },
            "source": "amadeus_api"
        }

        if tool_context:
            tool_context.state["hotel_search"] = result
            if hotels:
                tool_context.state["cheapest_hotel"] = hotels[0]

        return result

    except ResponseError as error:
        error_msg = f"Amadeus API Error: Status {error.response.status_code}"
        print(f"\n{'='*60}")
        print(f"🔍 AMADEUS API ERROR DETAILS")
        print(f"{'='*60}")
        print(f"Status Code: {error.response.status_code}")
        print(f"City: {city}")
        print(f"Dates: {check_in_date} to {check_out_date}")
        try:
            import json
            error_body = error.response.body
            print(f"\nAPI Response Body:")
            print(json.dumps(error_body, indent=2))
        except:
            print(f"Response: {error}")
        print(f"{'='*60}\n")

        # Return error details instead of falling back to mock data
        return {
            "status": "error",
            "error_code": error.response.status_code,
            "message": str(error),
            "city": city,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "source": "amadeus_api_error"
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


def _generate_mock_hotels(city: str, check_in_date: str, check_out_date: str,
                          adults: int, tool_context: ToolContext = None) -> Dict[str, Any]:
    """Generate realistic mock hotel data as fallback."""
    import random

    city_code = convert_city_to_iata(city)
    nights = _calculate_nights(check_in_date, check_out_date)

    # Mock hotel data for Mumbai
    hotel_templates = {
        "budget": [
            {"name": "Hotel Suba Palace", "area": "Colaba",
                "rating": "3", "price_per_night": 2200},
            {"name": "Residency Hotel", "area": "Andheri",
                "rating": "3", "price_per_night": 1800},
            {"name": "Hotel Accord", "area": "Mumbai Central",
                "rating": "3", "price_per_night": 2000},
            {"name": "Astoria Hotel", "area": "Marine Drive",
                "rating": "3", "price_per_night": 2500},
            {"name": "West End Hotel", "area": "Near Gateway",
                "rating": "3", "price_per_night": 2300}
        ],
        "mid_range": [
            {"name": "The Gordon House Hotel", "area": "Colaba",
                "rating": "4", "price_per_night": 4500},
            {"name": "Hotel Marine Plaza", "area": "Marine Drive",
                "rating": "4", "price_per_night": 5200},
            {"name": "The Ambassador", "area": "Churchgate",
                "rating": "4", "price_per_night": 4800},
            {"name": "Fariyas Hotel", "area": "Colaba",
                "rating": "4", "price_per_night": 5000},
            {"name": "Hotel Sea Green", "area": "Marine Drive",
                "rating": "4", "price_per_night": 4200}
        ],
        "luxury": [
            {"name": "The Taj Mahal Palace", "area": "Colaba",
                "rating": "5", "price_per_night": 18000},
            {"name": "The Oberoi Mumbai", "area": "Nariman Point",
                "rating": "5", "price_per_night": 15000},
            {"name": "ITC Grand Central", "area": "Parel",
                "rating": "5", "price_per_night": 12000},
            {"name": "JW Marriott Mumbai", "area": "Juhu",
                "rating": "5", "price_per_night": 13500},
            {"name": "Trident Nariman Point", "area": "Nariman Point",
                "rating": "5", "price_per_night": 11000}
        ]
    }

    all_hotels = []
    hotel_id = 1000

    for category, hotels in hotel_templates.items():
        for hotel_data in hotels:
            price_per_night = hotel_data["price_per_night"] + \
                random.randint(-200, 200)
            total_price = price_per_night * nights

            hotel_info = {
                "hotel_id": f"MOCK{hotel_id}",
                "name": hotel_data["name"],
                "rating": hotel_data["rating"],
                "city_code": city_code,
                "area": hotel_data["area"],
                "price_total": round(total_price, 2),
                "price_per_night": price_per_night,
                "currency": "INR",
                "original_price": round(total_price / 83, 2),
                "original_currency": "USD",
                "room_type": "Standard" if category == "budget" else "Deluxe" if category == "mid_range" else "Suite",
                "beds": 2 if adults > 1 else 1,
                "check_in": check_in_date,
                "check_out": check_out_date,
                "guests": adults,
                "amenities": _get_amenities(category)
            }
            all_hotels.append(hotel_info)
            hotel_id += 1

    # Sort by price
    all_hotels.sort(key=lambda x: x["price_total"])

    budget = [h for h in all_hotels if h['price_per_night'] < 3000]
    mid_range = [h for h in all_hotels if 3000 <= h['price_per_night'] < 7000]
    luxury = [h for h in all_hotels if h['price_per_night'] >= 7000]

    result = {
        "status": "success",
        "city": city,
        "city_code": city_code,
        "check_in": check_in_date,
        "check_out": check_out_date,
        "nights": nights,
        "guests": adults,
        "total_hotels": len(all_hotels),
        "all_hotels": all_hotels,
        "by_category": {
            "budget": budget,
            "mid_range": mid_range,
            "luxury": luxury
        },
        "source": "mock_data_fallback",
        "note": "Using mock hotel data - Amadeus Test API unavailable"
    }

    if tool_context:
        tool_context.state["hotel_search"] = result
        if all_hotels:
            tool_context.state["cheapest_hotel"] = all_hotels[0]

    return result


def _get_amenities(category: str) -> List[str]:
    """Get typical amenities for hotel category."""
    base = ["WiFi", "24-hour Front Desk", "Room Service"]

    if category == "budget":
        return base + ["Air Conditioning"]
    elif category == "mid_range":
        return base + ["Air Conditioning", "Restaurant", "Gym", "Laundry"]
    else:  # luxury
        return base + ["Air Conditioning", "Restaurant", "Spa", "Pool", "Gym", "Bar", "Concierge", "Airport Transfer"]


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
            "source": search_result.get("source", "amadeus_api")
        }

        if tool_context:
            tool_context.state["hotel_recommendations"] = result

        return result

    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to recommend hotels by budget: {str(e)}"
        }
