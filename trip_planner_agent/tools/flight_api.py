"""Flight search API tool using Amadeus for real flight data."""

import os
import re
from datetime import datetime, timedelta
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

    # Use test environment (default for self-service keys)
    return Client(
        client_id=api_key,
        client_secret=api_secret,
        hostname='test'  # Use test.api.amadeus.com
    )


def convert_airport_code(city_or_code: str) -> str:
    """Convert city name to IATA airport code."""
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
        "madurai": "IXM",  # Madurai Airport
        "new york": "JFK",
        "london": "LHR",
        "paris": "CDG",
        "dubai": "DXB",
        "singapore": "SIN",
        "bangkok": "BKK",
        "tokyo": "NRT",
        "sydney": "SYD",
        "paradise": "PPP",
    }

    city_lower = city_or_code.lower().strip()
    return city_to_code.get(city_lower, city_or_code.upper())


def parse_duration(duration_str: str) -> int:
    """
    Parse ISO 8601 duration format (e.g., PT2H30M) to minutes.

    Args:
        duration_str: Duration in ISO 8601 format

    Returns:
        Total duration in minutes
    """
    hours = 0
    minutes = 0

    # Match hours
    hour_match = re.search(r'(\d+)H', duration_str)
    if hour_match:
        hours = int(hour_match.group(1))

    # Match minutes
    min_match = re.search(r'(\d+)M', duration_str)
    if min_match:
        minutes = int(min_match.group(1))

    return hours * 60 + minutes


def search_flights(origin: str, destination: str, departure_date: str,
                   adults: int = 1, tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Search for flights using Amadeus API.

    Args:
        origin: Origin city/airport code (e.g., "Chennai" or "MAA")
        destination: Destination city/airport code (e.g., "Mumbai" or "BOM")
        departure_date: Departure date in YYYY-MM-DD format
        adults: Number of adult passengers (optional, defaults to 1)
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with available flights and prices
    """
    try:
        # Convert city names to IATA codes
        origin_code = convert_airport_code(origin)
        dest_code = convert_airport_code(destination)

        # Initialize Amadeus client
        amadeus = get_amadeus_client()

        # Search for flight offers
        response = amadeus.shopping.flight_offers_search.get(
            originLocationCode=origin_code,
            destinationLocationCode=dest_code,
            departureDate=departure_date,
            adults=adults,
            max=10  # Get top 10 results
        )

        # Parse response
        flights = []
        for offer in response.data:
            # Get first itinerary (outbound)
            itinerary = offer['itineraries'][0]
            first_segment = itinerary['segments'][0]
            last_segment = itinerary['segments'][-1]

            # Calculate duration
            duration_str = itinerary['duration']  # Format: PT2H30M
            duration_minutes = parse_duration(duration_str)

            # Get price
            price = float(offer['price']['total'])
            currency = offer['price']['currency']

            # Convert to INR if needed (approximate conversion)
            if currency == 'USD':
                price_inr = price * 83  # Approximate USD to INR
            elif currency == 'EUR':
                price_inr = price * 90  # Approximate EUR to INR
            else:
                price_inr = price  # Assume INR

            flight_info = {
                "flight_number": f"{first_segment['carrierCode']}{first_segment['number']}",
                "airline": first_segment['carrierCode'],
                "airline_name": first_segment.get('operating', {}).get('carrierCode', first_segment['carrierCode']),
                "origin": origin_code,
                "destination": dest_code,
                "departure_date": departure_date,
                "departure_time": first_segment['departure']['at'].split('T')[1][:5],
                "arrival_time": last_segment['arrival']['at'].split('T')[1][:5],
                "duration_minutes": duration_minutes,
                "price_inr": round(price_inr, 2),
                "price_original": price,
                "currency": currency,
                "seats_available": offer.get('numberOfBookableSeats', 'N/A'),
                "stops": len(itinerary['segments']) - 1
            }
            flights.append(flight_info)

        # Sort by price
        flights.sort(key=lambda x: x["price_inr"])

        result = {
            "status": "success",
            "route": f"{origin_code} → {dest_code}",
            "departure_date": departure_date,
            "flights": flights,
            "cheapest_price": flights[0]["price_inr"] if flights else 0,
            "source": "amadeus_api"
        }

        if tool_context:
            route_key = f"{origin_code}_{dest_code}_{departure_date}"
            if "flight_searches" not in tool_context.state:
                tool_context.state["flight_searches"] = {}
            tool_context.state["flight_searches"][route_key] = result

        return result

    except ResponseError as error:
        print(f"\n{'='*60}")
        print(f"🔍 AMADEUS FLIGHT API ERROR DETAILS")
        print(f"{'='*60}")
        print(f"Status Code: {error.response.status_code}")
        print(f"Route: {origin} -> {destination}")
        print(f"Date: {departure_date}")
        try:
            import json
            error_body = error.response.body
            print(f"\nAPI Response Body:")
            print(json.dumps(error_body, indent=2))
        except:
            print(f"Response: {error}")
        print(f"{'='*60}\n")

        # Return error instead of mock data
        return {
            "status": "error",
            "error_code": error.response.status_code,
            "message": str(error),
            "route": f"{origin} → {destination}",
            "departure_date": departure_date,
            "source": "amadeus_api_error"
        }
    except Exception as e:
        print(f"Error searching flights: {e}")
        return {
            "status": "error",
            "message": f"Failed to search flights: {str(e)}",
            "origin": origin,
            "destination": destination
        }


def search_round_trip_flights(origin: str, destination: str, departure_date: str,
                              return_date: str, adults: int = 1,
                              tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Search for round trip flights using Amadeus API.

    Args:
        origin: Origin city (e.g., "Chennai")
        destination: Destination city (e.g., "Mumbai")
        departure_date: Outbound date in YYYY-MM-DD format
        return_date: Return date in YYYY-MM-DD format
        adults: Number of adult passengers (optional, defaults to 1)
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with outbound and return flights with total cost
    """
    try:
        # Search outbound flights
        outbound_result = search_flights(
            origin, destination, departure_date, adults, tool_context)

        if outbound_result["status"] != "success":
            return outbound_result

        # Search return flights
        return_result = search_flights(
            destination, origin, return_date, adults, tool_context)

        if return_result["status"] != "success":
            return return_result

        # Calculate total cost
        outbound_cheapest = outbound_result["cheapest_price"]
        return_cheapest = return_result["cheapest_price"]
        total_cost = outbound_cheapest + return_cheapest

        # Convert codes for display
        origin_code = convert_airport_code(origin)
        dest_code = convert_airport_code(destination)

        result = {
            "status": "success",
            "round_trip": True,
            "origin": origin_code,
            "destination": dest_code,
            "outbound": {
                "date": departure_date,
                "flights": outbound_result["flights"][:5],  # Top 5
                "cheapest_price": outbound_cheapest
            },
            "return": {
                "date": return_date,
                "flights": return_result["flights"][:5],  # Top 5
                "cheapest_price": return_cheapest
            },
            "total_cost": round(total_cost, 2),
            "currency": "INR",
            "source": "amadeus_api"
        }

        if tool_context:
            tool_context.state["round_trip_flights"] = result
            tool_context.state["flight_total_cost"] = total_cost

        return result

    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to search round trip flights: {str(e)}"
        }


def check_budget_compliance(total_cost: float, max_budget: float,
                            tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Check if the total trip cost is within budget.

    Args:
        total_cost: Total cost of flights in INR
        max_budget: Maximum budget in INR
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with budget compliance status
    """
    try:
        within_budget = total_cost <= max_budget
        remaining = max_budget - total_cost if within_budget else 0
        overage = total_cost - max_budget if not within_budget else 0

        result = {
            "status": "success",
            "total_cost": total_cost,
            "max_budget": max_budget,
            "within_budget": within_budget,
            "remaining": remaining,
            "overage": overage,
            "recommendation": "Trip is affordable!" if within_budget else f"Over budget by ₹{overage}"
        }

        if tool_context:
            tool_context.state["budget_check"] = result

        return result
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to check budget: {str(e)}"
        }
