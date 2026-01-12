"""Tools for trip planning agents."""

from .weather_api import (
    get_weekend_dates,
    get_city_weather,
    find_suitable_weekend,
    get_city_coordinates,
    get_current_date
)

from .flight_api import (
    search_flights,
    search_round_trip_flights,
    check_budget_compliance
)

from .hotel_api import (
    search_hotels,
    recommend_hotels_by_budget
)

__all__ = [
    'get_weekend_dates',
    'get_city_weather',
    'find_suitable_weekend',
    'get_city_coordinates',
    'get_current_date',
    'search_flights',
    'search_round_trip_flights',
    'check_budget_compliance',
    'search_hotels',
    'recommend_hotels_by_budget'
]
