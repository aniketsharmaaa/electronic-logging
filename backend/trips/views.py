from datetime import date

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .hos_engine import plan_hos_logs
from .ors import OpenRouteServiceClient, OpenRouteServiceError
from .serializers import TripPlanRequestSerializer


class TripPlanView(APIView):
    # Handle POST /plan - validate input, compute route and HOS logs.
    # Validates the incoming request, calls the routing client to build a
    # route, then delegates to `plan_hos_logs` to produce daily log sheets.
    # The response contains the route summary, computed stops, and logs.
    def post(self, request):

        serializer = TripPlanRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            route_plan = OpenRouteServiceClient().build_route(
                current_location=data["current_location"],
                pickup_location=data["pickup_location"],
                dropoff_location=data["dropoff_location"],
            )
            pickup_miles = route_plan.legs[0].distance_miles if route_plan.legs else 0
            log_sheets = plan_hos_logs(
                total_miles=route_plan.total_miles,
                pickup_miles=pickup_miles,
                pickup_location=data["pickup_location"],
                dropoff_location=data["dropoff_location"],
                start_location=data["current_location"],
                current_cycle_used=data["current_cycle_used"],
                start_date=date.today(),
            )
        except (OpenRouteServiceError, ValueError) as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        stops = _build_stops(
            route_plan, log_sheets, data["pickup_location"], data["dropoff_location"]
        )
        return Response(
            {
                "route": {
                    "total_miles": round(route_plan.total_miles),
                    "total_drive_hours": round(route_plan.total_drive_hours, 1),
                    "geometry": route_plan.geometry,
                    "waypoints": route_plan.waypoints,
                },
                "stops": stops,
                "log_sheets": log_sheets,
            }
        )


def _build_stops(
    route_plan, log_sheets, pickup_location: str, dropoff_location: str
) -> list[dict]:
    # Build a small list of notable stops (pickup, dropoff, fuel) used by UI.
    # Each stop includes coordinates, an arrival_time derived from log remarks,
    # and a mileage-from-start value. Fuel stops are placed at fixed intervals.

    pickup_miles = route_plan.legs[0].distance_miles if route_plan.legs else 0
    waypoint_lookup = {
        "pickup": route_plan.waypoints[1],
        "dropoff": route_plan.waypoints[2],
    }
    stops = [
        {
            "type": "pickup",
            "location": pickup_location,
            "coords": {
                "lat": waypoint_lookup["pickup"]["lat"],
                "lng": waypoint_lookup["pickup"]["lng"],
            },
            "arrival_time": _first_remark_time(log_sheets, "Pickup"),
            "duration_minutes": 60,
            "miles_from_start": round(pickup_miles),
        },
        {
            "type": "dropoff",
            "location": dropoff_location,
            "coords": {
                "lat": waypoint_lookup["dropoff"]["lat"],
                "lng": waypoint_lookup["dropoff"]["lng"],
            },
            "arrival_time": _first_remark_time(log_sheets, "Dropoff"),
            "duration_minutes": 60,
            "miles_from_start": round(route_plan.total_miles),
        },
    ]
    fuel_mile = 1000
    while fuel_mile < route_plan.total_miles:
        ratio = fuel_mile / route_plan.total_miles
        start = route_plan.waypoints[0]
        end = route_plan.waypoints[-1]
        stops.append(
            {
                "type": "fuel",
                "location": f"Fuel stop near mile {fuel_mile}",
                "coords": {
                    "lat": start["lat"] + (end["lat"] - start["lat"]) * ratio,
                    "lng": start["lng"] + (end["lng"] - start["lng"]) * ratio,
                },
                "arrival_time": _first_remark_time(log_sheets, "Fuel"),
                "duration_minutes": 30,
                "miles_from_start": fuel_mile,
            }
        )
        fuel_mile += 1000
    return sorted(stops, key=lambda stop: stop["miles_from_start"])


def _first_remark_time(log_sheets: list[dict], keyword: str) -> str:
    # Find the first remark containing `keyword` and return its day/time.
    # Returns a string like 'Day N, HH:MM' or 'TBD' when not found. Used to
    # provide arrival/remark times for UI stop summaries.
    for day in log_sheets:
        for remark in day["remarks"]:
            if keyword.lower() in remark.lower():
                return f"Day {day['day_number']}, {remark.split(' - ', 1)[0]}"
    return "TBD"
