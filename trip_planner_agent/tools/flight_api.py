"""Flight search API tool using SerpAPI for Google Flights data."""

import os
import logging
import requests
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List
from google.adk.tools import ToolContext

# Configure logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


def get_serpapi_key() -> str:
    """Get SerpAPI key from environment variables."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
        logger.error("SERPAPI_API_KEY environment variable not found")
        raise ValueError("SERPAPI_API_KEY environment variable is required")
    logger.debug("SerpAPI key retrieved successfully")
    return api_key


def convert_airport_code(city_or_code: str) -> str:
    """Convert city name to IATA airport code."""
    city_to_code = {
        "chennai": "MAA",
        "mumbai": "BOM",
        "bombay": "BOM",  # Bombay is old name for Mumbai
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
        "madurai": "IXM",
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
    code = city_to_code.get(city_lower, city_or_code.upper())

    if city_lower in city_to_code:
        logger.debug(
            f"Converted city '{city_or_code}' to airport code '{code}'")
    else:
        logger.debug(f"Using airport code as-is: '{code}'")

    return code


def search_flights(origin: str, destination: str, departure_date: str,
                   adults: int = 1, tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Search for flights using SerpAPI Google Flights.

    Args:
        origin: Origin city/airport code (e.g., "Chennai" or "MAA")
        destination: Destination city/airport code (e.g., "Mumbai" or "BOM")
        departure_date: Departure date in YYYY-MM-DD format
        adults: Number of adult passengers (optional, defaults to 1)
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with available flights and prices
    """
    logger.info(
        f"Searching flights: {origin} → {destination} on {departure_date} for {adults} adult(s)")

    try:
        # Convert city names to IATA codes
        origin_code = convert_airport_code(origin)
        dest_code = convert_airport_code(destination)

        # Get SerpAPI key
        api_key = get_serpapi_key()

        # Make request to SerpAPI
        params = {
            "engine": "google_flights",
            "departure_id": origin_code,
            "arrival_id": dest_code,
            "outbound_date": departure_date,
            "adults": adults,
            "currency": "USD",
            "hl": "en",
            "type": "2",  # One way
            "api_key": api_key
        }

        response = requests.get("https://serpapi.com/search", params=params)
        response.raise_for_status()
        data = response.json()

        # Check if search was successful
        if data.get("search_metadata", {}).get("status") != "Success":
            error_msg = data.get("error", "Unknown error")
            logger.error(f"SerpAPI flight search failed: {error_msg}")
            return {
                "status": "error",
                "message": "Failed to fetch flights from SerpAPI",
                "route": f"{origin_code} → {dest_code}",
                "departure_date": departure_date,
                "source": "serpapi"
            }

        # Parse flights from best_flights or other_flights
        flights = []
        all_flights = data.get("best_flights", []) + \
            data.get("other_flights", [])

        for flight_option in all_flights[:10]:  # Limit to top 10
            try:
                flight_segments = flight_option.get("flights", [])
                if not flight_segments:
                    continue

                # First and last segment for timing
                first_segment = flight_segments[0]
                last_segment = flight_segments[-1]

                # Parse departure and arrival times
                departure_str = first_segment.get(
                    "departure_airport", {}).get("time", "")
                arrival_str = last_segment.get(
                    "arrival_airport", {}).get("time", "")

                # Extract time parts
                departure_time = ""
                arrival_time = ""
                if departure_str:
                    departure_time = departure_str.split(
                        " ")[-1] if " " in departure_str else ""
                if arrival_str:
                    arrival_time = arrival_str.split(
                        " ")[-1] if " " in arrival_str else ""

                # Get price
                price_usd = flight_option.get("price", 0)
                # Convert USD to INR (approximate)
                price_inr = price_usd * 83

                # Get airline info
                airline = first_segment.get("airline", "Unknown")
                airline_name = first_segment.get("airline", "Unknown")
                flight_number = first_segment.get("flight_number", "N/A")

                # Get duration
                duration_minutes = flight_option.get("total_duration", 0)

                # Get stops
                stops = len(flight_segments) - 1

                flight_info = {
                    "flight_number": flight_number,
                    "airline": airline,
                    "airline_name": airline_name,
                    "origin": origin_code,
                    "destination": dest_code,
                    "departure_date": departure_date,
                    "departure_time": departure_time,
                    "arrival_time": arrival_time,
                    "duration_minutes": duration_minutes,
                    "price_inr": round(price_inr, 2),
                    "price_original": price_usd,
                    "currency": "USD",
                    "seats_available": "Available",
                    "stops": stops,
                    "aircraft": first_segment.get("airplane", "N/A")
                }
                flights.append(flight_info)
            except Exception as e:
                print(f"Error parsing flight: {e}")
                continue

        # Sort by price
        flights.sort(key=lambda x: x["price_inr"])

        logger.info(
            f"Found {len(flights)} flights for {origin_code} → {dest_code} on {departure_date}. Cheapest: ₹{flights[0]['price_inr'] if flights else 0}")

        result = {
            "status": "success",
            "route": f"{origin_code} → {dest_code}",
            "departure_date": departure_date,
            "flights": flights,
            "cheapest_price": flights[0]["price_inr"] if flights else 0,
            "source": "serpapi"
        }

        if tool_context:
            route_key = f"{origin_code}_{dest_code}_{departure_date}"
            if "flight_searches" not in tool_context.state:
                tool_context.state["flight_searches"] = {}
            tool_context.state["flight_searches"][route_key] = result

        return result

    except requests.exceptions.RequestException as error:
        logger.error(
            f"SerpAPI flight API error for {origin} → {destination}: {error}", exc_info=True)
        print(f"\n{'='*60}")
        print(f"🔍 SERPAPI FLIGHT API ERROR DETAILS")
        print(f"{'='*60}")
        print(f"Error: {error}")
        print(f"Route: {origin} -> {destination}")
        print(f"Date: {departure_date}")
        print(f"{'='*60}\n")

        return {
            "status": "error",
            "message": str(error),
            "route": f"{origin} → {destination}",
            "departure_date": departure_date,
            "source": "serpapi_error"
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
    Search for round trip flights using SerpAPI Google Flights.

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
        origin_code = convert_airport_code(origin)
        dest_code = convert_airport_code(destination)
        api_key = get_serpapi_key()

        # Make request for round trip
        params = {
            "engine": "google_flights",
            "departure_id": origin_code,
            "arrival_id": dest_code,
            "outbound_date": departure_date,
            "return_date": return_date,
            "adults": adults,
            "currency": "USD",
            "hl": "en",
            "type": "1",  # Round trip
            "api_key": api_key
        }

        response = requests.get("https://serpapi.com/search", params=params)
        response.raise_for_status()
        data = response.json()

        # Debug: Log the API response status and flight data availability
        print(f"\n{'='*60}")
        print(f"🔍 SERPAPI ROUND TRIP FLIGHT API RESPONSE")
        print(f"{'='*60}")
        print(f"Route: {origin_code} → {dest_code}")
        print(f"Dates: {departure_date} to {return_date}")
        print(
            f"Search Status: {data.get('search_metadata', {}).get('status')}")
        print(f"Best Flights Found: {len(data.get('best_flights', []))}")
        print(f"Other Flights Found: {len(data.get('other_flights', []))}")
        if data.get("search_metadata", {}).get("status") != "Success":
            print(
                f"Error/Warning: {data.get('error') or data.get('search_metadata', {}).get('notice')}")
        print(f"{'='*60}\n")

        # Check if search was successful
        if data.get("search_metadata", {}).get("status") != "Success":
            return {
                "status": "error",
                "message": f"Failed to fetch round trip flights from SerpAPI: {data.get('error') or 'No flights available'}",
                "route": f"{origin_code} → {dest_code}",
                "outbound_date": departure_date,
                "return_date": return_date,
                "source": "serpapi"
            }

        # Parse best flights
        all_flights = data.get("best_flights", []) + \
            data.get("other_flights", [])

        # Check if we got any flights
        if not all_flights:
            return {
                "status": "error",
                "message": f"No flights available for {origin_code} → {dest_code} on {departure_date} to {return_date}. Try different dates or check if the route is available.",
                "route": f"{origin_code} → {dest_code}",
                "outbound_date": departure_date,
                "return_date": return_date,
                "source": "serpapi"
            }

        # Extract outbound and return flight info from the result
        outbound_flights = []
        return_flights = []

        # Process top 10 options
        for idx, flight_option in enumerate(all_flights[:10]):
            try:
                flight_segments = flight_option.get("flights", [])
                price_usd = flight_option.get("price", 0)
                price_inr = price_usd * 83
                flight_type = flight_option.get("type", "Round trip")

                # Debug: Log what we're parsing
                print(f"\nFlight Option {idx + 1} ({flight_type}):")
                print(f"  Price (USD): {price_usd}")
                print(f"  Total Segments: {len(flight_segments)}")

                if len(flight_segments) == 0:
                    print(f"  ⚠️  No segments found, skipping")
                    continue

                # For round trip, segments are separated by date
                # Outbound segments have departure date = outbound_date
                # Return segments have departure date = return_date
                outbound_segs = []
                return_segs = []

                for seg in flight_segments:
                    dep_time_str = seg.get(
                        "departure_airport", {}).get("time", "")
                    if dep_time_str.startswith(departure_date):
                        outbound_segs.append(seg)
                    elif dep_time_str.startswith(return_date):
                        return_segs.append(seg)

                print(
                    f"  Outbound segments: {len(outbound_segs)}, Return segments: {len(return_segs)}")

                # Process outbound flight
                if outbound_segs:
                    first_seg = outbound_segs[0]
                    last_seg = outbound_segs[-1]

                    outbound_time = first_seg.get(
                        "departure_airport", {}).get("time", "N/A")
                    outbound_airline = first_seg.get("airline", "Unknown")
                    outbound_flight_num = first_seg.get("flight_number", "N/A")
                    outbound_duration = sum(s.get("duration", 0)
                                            for s in outbound_segs)

                    outbound_info = {
                        "flight_number": outbound_flight_num,
                        "airline": outbound_airline,
                        "departure_time": outbound_time,
                        "duration_minutes": outbound_duration,
                        "price_inr": round(price_inr, 2),
                    }
                    outbound_flights.append(outbound_info)
                    print(
                        f"  ✓ Added outbound: {outbound_airline} {outbound_flight_num} ({outbound_duration}min)")

                # Process return flight
                if return_segs:
                    first_seg = return_segs[0]

                    return_time = first_seg.get(
                        "departure_airport", {}).get("time", "N/A")
                    return_airline = first_seg.get("airline", "Unknown")
                    return_flight_num = first_seg.get("flight_number", "N/A")
                    return_duration = sum(s.get("duration", 0)
                                          for s in return_segs)

                    return_info = {
                        "flight_number": return_flight_num,
                        "airline": return_airline,
                        "departure_time": return_time,
                        "duration_minutes": return_duration,
                        # Approximate split
                        "price_inr": round(price_inr / 2, 2),
                    }
                    return_flights.append(return_info)
                    print(
                        f"  ✓ Added return: {return_airline} {return_flight_num} ({return_duration}min)")

            except Exception as e:
                print(f"Error parsing flight option {idx + 1}: {str(e)}")
                import traceback
                traceback.print_exc()
                continue

        # Get cheapest prices
        outbound_cheapest = outbound_flights[0]["price_inr"] if outbound_flights else 0
        return_cheapest = return_flights[0]["price_inr"] if return_flights else 0
        total_cost = outbound_cheapest + return_cheapest

        # FALLBACK: If no return flights found in round trip response, search separately
        # This happens for longer trips where SerpAPI doesn't combine them
        if outbound_flights and not return_flights:
            print(
                f"\n⚠️  No return flights in round trip response. Searching return leg separately...")
            print(
                f"    Searching: {dest_code} → {origin_code} on {return_date}")

            # Search for return leg as one-way flight
            return_search = search_flights(
                destination, origin, return_date, adults, tool_context)

            if return_search.get("status") == "success" and return_search.get("flights"):
                # Use the return flights from the separate search
                # Top 5 return options
                return_flights = return_search["flights"][:5]
                return_cheapest = return_flights[0]["price_inr"] if return_flights else 0
                total_cost = outbound_cheapest + return_cheapest
                print(
                    f"    ✓ Found {len(return_flights)} return flight options via separate search")
            else:
                print(f"    ⚠️  No return flights found for {return_date}")

        # Check if we successfully parsed any flights
        if not outbound_flights:
            print(
                f"\n⚠️  WARNING: No outbound flights were parsed, but API returned {len(all_flights)} flight options")
            print(
                f"This may indicate a parsing issue with the SerpAPI response structure.")
            return {
                "status": "error",
                "message": f"Successfully connected to SerpAPI but unable to parse flight data for {origin_code} → {dest_code}. Please try again or contact support.",
                "route": f"{origin_code} → {dest_code}",
                "outbound_date": departure_date,
                "return_date": return_date,
                "source": "serpapi",
                "api_data_available": len(all_flights) > 0
            }

        result = {
            "status": "success",
            "round_trip": True,
            "origin": origin_code,
            "destination": dest_code,
            "outbound": {
                "date": departure_date,
                "flights": outbound_flights,
                "cheapest_price": outbound_cheapest
            },
            "return": {
                "date": return_date,
                "flights": return_flights,
                "cheapest_price": return_cheapest
            },
            "total_cost": round(total_cost, 2),
            "currency": "INR",
            "source": "serpapi"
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


def find_best_flight_dates(origin: str, destination: str, start_date: str, end_date: str,
                           trip_duration_days: int = 0, adults: int = 1,
                           tool_context: ToolContext = None) -> Dict[str, Any]:
    """
    Search across a date range to find the best flight prices.

    This function searches multiple departure dates within the specified range
    and recommends the cheapest options. Supports both one-way and round-trip searches.

    Args:
        origin: Origin city (e.g., "Chennai")
        destination: Destination city (e.g., "Mumbai")
        start_date: Earliest departure date in YYYY-MM-DD format
        end_date: Latest departure date in YYYY-MM-DD format
        trip_duration_days: Length of trip in days. Use 0 for one-way flights (default: 0)
        adults: Number of adult passengers (default: 1)
        tool_context: ADK tool context for state management

    Returns:
        Dictionary with best flight dates, full flight details, and prices across the date range
    """
    try:
        origin_code = convert_airport_code(origin)
        dest_code = convert_airport_code(destination)

        # Determine if one-way or round-trip
        is_one_way = trip_duration_days == 0

        # Parse dates
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")

        # Validate date range
        if start >= end:
            return {
                "status": "error",
                "message": "Start date must be before end date"
            }

        # Limit search to reasonable range (max 30 days to avoid too many API calls)
        days_to_search = min((end - start).days + 1, 30)

        print(f"\n{'='*60}")
        print(f"🔍 SEARCHING BEST FLIGHT PRICES")
        print(f"{'='*60}")
        print(f"Route: {origin_code} → {dest_code}")
        print(
            f"Trip Type: {'One-way' if is_one_way else f'Round-trip ({trip_duration_days} days)'}")
        print(f"Date Range: {start_date} to {end_date}")
        print(f"Searching {days_to_search} departure dates...")
        print(f"{'='*60}\n")

        all_options = []

        # Search each date in the range
        for day_offset in range(days_to_search):
            departure_date = start + timedelta(days=day_offset)
            departure_str = departure_date.strftime("%Y-%m-%d")

            print(f"Checking: {departure_str}...", end=" ")

            if is_one_way:
                # Search one-way flights
                result = search_flights(
                    origin, destination, departure_str, adults, tool_context)

                if result.get("status") == "success" and result.get("flights"):
                    flights = result.get("flights", [])
                    cheapest_price = flights[0]["price_inr"] if flights else 0
                    all_options.append({
                        "departure_date": departure_str,
                        "return_date": None,
                        "is_one_way": True,
                        "total_cost": cheapest_price,
                        "flights": flights[:5],  # Top 5 options for this date
                    })
                    print(f"₹{cheapest_price}")
                else:
                    print(f"No flights")
            else:
                # Search round trip
                return_date = departure_date + \
                    timedelta(days=trip_duration_days)
                return_str = return_date.strftime("%Y-%m-%d")

                result = search_round_trip_flights(
                    origin, destination, departure_str, return_str, adults, tool_context
                )

                if result.get("status") == "success":
                    total_cost = result.get("total_cost", 0)
                    all_options.append({
                        "departure_date": departure_str,
                        "return_date": return_str,
                        "is_one_way": False,
                        "total_cost": total_cost,
                        "outbound_flights": result.get("outbound", {}).get("flights", [])[:3],
                        "return_flights": result.get("return", {}).get("flights", [])[:3],
                    })
                    print(f"₹{total_cost}")
                else:
                    print(f"No flights")

        if not all_options:
            return {
                "status": "error",
                "message": f"No flights found in the date range {start_date} to {end_date}",
                "origin": origin_code,
                "destination": dest_code
            }

        # Sort by price to find best deals
        all_options.sort(key=lambda x: x["total_cost"])

        best_option = all_options[0]

        print(f"\n{'='*60}")
        print(f"✅ BEST PRICE FOUND")
        print(f"{'='*60}")
        print(f"Best Departure: {best_option['departure_date']}")
        if not is_one_way:
            print(f"Return: {best_option['return_date']}")
        print(f"Total Cost: ₹{best_option['total_cost']}")
        if is_one_way and best_option.get('flights'):
            print(
                f"Cheapest Flight: {best_option['flights'][0].get('airline')} {best_option['flights'][0].get('flight_number')}")
        print(f"{'='*60}\n")

        result = {
            "status": "success",
            "route": f"{origin_code} → {dest_code}",
            "trip_type": "one-way" if is_one_way else "round-trip",
            "date_range_searched": f"{start_date} to {end_date}",
            "trip_duration_days": trip_duration_days if not is_one_way else None,
            "best_option": best_option,
            "alternative_dates": all_options[1:6],  # Next 5 alternatives
            "total_options_found": len(all_options),
            "price_range": {
                "cheapest": all_options[0]["total_cost"],
                "most_expensive": all_options[-1]["total_cost"],
                "savings": all_options[-1]["total_cost"] - all_options[0]["total_cost"]
            },
            "source": "serpapi"
        }

        if tool_context:
            tool_context.state["best_flight_dates"] = result

        return result

    except Exception as e:
        print(f"Error finding best flight dates: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": f"Failed to search date range: {str(e)}",
            "origin": origin,
            "destination": destination
        }
