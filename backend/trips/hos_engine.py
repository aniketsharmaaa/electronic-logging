from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from math import isclose
from typing import Literal

DutyStatus = Literal["off_duty", "sleeper_berth", "driving", "on_duty_not_driving"]

AVERAGE_SPEED_MPH = 55.0
MAX_DRIVING_HOURS = 11.0
MAX_DUTY_WINDOW_HOURS = 14.0
BREAK_AFTER_DRIVING_HOURS = 8.0
BREAK_DURATION_HOURS = 0.5
DAILY_REST_HOURS = 10.0
PRETRIP_HOURS = 0.25
PICKUP_HOURS = 1.0
DROPOFF_HOURS = 1.0
FUEL_STOP_INTERVAL_MILES = 1000.0
FUEL_STOP_HOURS = 0.5
CYCLE_LIMIT_HOURS = 70.0
RESTART_HOURS = 34.0
SHIFT_START_HOUR = 8.0


@dataclass(frozen=True)
class StopMilestone:
    type: str
    location: str
    miles_from_start: float
    duration_hours: float
    label: str


# Small immutable record describing a service event (fuel, pickup, dropoff)
# along the route. Used by the planner to schedule stops.


# Generate HOS-compliant daily log sheets for a multi-stop route.
# Returns a list of day dictionaries with `segments`, `totals`, and
# human-readable `remarks`. Respects driving limits, breaks, and
# cycle restarts while scheduling fuel/pickup/dropoff stops.
def plan_hos_logs(
    *,
    total_miles: float,
    current_cycle_used: float,
    pickup_miles: float,
    pickup_location: str,
    dropoff_location: str,
    start_location: str,
    start_date: date | None = None,
) -> list[dict]:
    if total_miles <= 0:
        raise ValueError("Route distance must be greater than zero.")
    if not 0 <= current_cycle_used <= CYCLE_LIMIT_HOURS:
        raise ValueError("Current cycle used must be between 0 and 70 hours.")

    service_stops = _build_service_stops(
        total_miles=total_miles,
        pickup_miles=pickup_miles,
        pickup_location=pickup_location,
        dropoff_location=dropoff_location,
    )
    cursor_miles = 0.0
    cycle_remaining = CYCLE_LIMIT_HOURS - current_cycle_used
    active_date = start_date or date.today()
    day_index = 0
    logs: list[dict] = []

    while cursor_miles < total_miles - 0.01 or service_stops:
        day_index += 1
        day = _new_day(active_date, day_index)
        current_time = SHIFT_START_HOUR
        shift_elapsed = 0.0
        drive_since_break = 0.0
        driving_today = 0.0
        current_location = (
            start_location
            if cursor_miles == 0
            else _nearest_location(service_stops, dropoff_location)
        )
        restart_scheduled = False

        _add_segment(day, "off_duty", 0.0, SHIFT_START_HOUR, "Rest", current_location)
        current_time = _add_on_duty_event(
            day,
            current_time,
            PRETRIP_HOURS,
            "Pre-trip inspection",
            current_location,
        )
        shift_elapsed += PRETRIP_HOURS
        cycle_remaining -= PRETRIP_HOURS

        if cycle_remaining <= 0:
            active_date, day_index, cycle_remaining = _append_restart(
                logs, day, active_date, day_index
            )
            continue

        while current_time < 24.0 and cursor_miles < total_miles - 0.01:
            next_stop = (
                service_stops[0]
                if service_stops
                else StopMilestone(
                    type="dropoff",
                    location=dropoff_location,
                    miles_from_start=total_miles,
                    duration_hours=0,
                    label="Dropoff",
                )
            )
            miles_to_next = max(0.0, next_stop.miles_from_start - cursor_miles)
            hours_to_next = miles_to_next / AVERAGE_SPEED_MPH
            drive_capacity = min(
                MAX_DRIVING_HOURS - driving_today,
                MAX_DUTY_WINDOW_HOURS - shift_elapsed,
                BREAK_AFTER_DRIVING_HOURS - drive_since_break,
                max(0.0, cycle_remaining),
                max(0.0, 24.0 - current_time),
            )

            if drive_capacity <= 0.001:
                if (
                    drive_since_break >= BREAK_AFTER_DRIVING_HOURS - 0.001
                    and current_time + BREAK_DURATION_HOURS <= 24.0
                ):
                    current_time = _add_on_duty_event(
                        day,
                        current_time,
                        BREAK_DURATION_HOURS,
                        "30-min break",
                        current_location,
                    )
                    shift_elapsed += BREAK_DURATION_HOURS
                    cycle_remaining -= BREAK_DURATION_HOURS
                    drive_since_break = 0.0
                    continue
                if cycle_remaining <= 0.001:
                    active_date, day_index, cycle_remaining = _append_restart(
                        logs, day, active_date, day_index
                    )
                    restart_scheduled = True
                    break
                break

            drive_hours = min(hours_to_next, drive_capacity)
            if drive_hours > 0:
                end_time = current_time + drive_hours
                cursor_miles += drive_hours * AVERAGE_SPEED_MPH
                _add_segment(
                    day, "driving", current_time, end_time, "Drive", current_location
                )
                current_time = end_time
                shift_elapsed += drive_hours
                driving_today += drive_hours
                drive_since_break += drive_hours
                cycle_remaining -= drive_hours

            if hours_to_next <= drive_capacity + 0.001 and service_stops:
                stop = service_stops.pop(0)
                cursor_miles = stop.miles_from_start
                current_location = stop.location
                if stop.duration_hours > 0:
                    if cycle_remaining < stop.duration_hours:
                        active_date, day_index, cycle_remaining = _append_restart(
                            logs, day, active_date, day_index
                        )
                        restart_scheduled = True
                        break
                    current_time = _add_on_duty_event(
                        day,
                        current_time,
                        stop.duration_hours,
                        stop.label,
                        stop.location,
                    )
                    shift_elapsed += stop.duration_hours
                    cycle_remaining -= stop.duration_hours
                    if stop.type in {"break", "fuel"}:
                        drive_since_break = 0.0

        _finish_day(day, current_time, current_location)
        if restart_scheduled:
            continue
        logs.append(_finalize_day(day))
        active_date = active_date + timedelta(days=1)

    return logs


# Create an ordered list of service stops (fuel/pickup/dropoff).
# Fuel stops are added at fixed intervals, then pickup and dropoff
# milestones are appended and the list is sorted by distance.
def _build_service_stops(
    *,
    total_miles: float,
    pickup_miles: float,
    pickup_location: str,
    dropoff_location: str,
) -> list[StopMilestone]:
    stops: list[StopMilestone] = []
    next_fuel = FUEL_STOP_INTERVAL_MILES
    while next_fuel < total_miles:
        stops.append(
            StopMilestone(
                "fuel",
                f"Fuel stop near mile {next_fuel:.0f}",
                next_fuel,
                FUEL_STOP_HOURS,
                "Fuel stop",
            )
        )
        next_fuel += FUEL_STOP_INTERVAL_MILES
    stops.append(
        StopMilestone(
            "pickup",
            pickup_location,
            min(pickup_miles, total_miles),
            PICKUP_HOURS,
            "Pickup - 1hr",
        )
    )
    stops.append(
        StopMilestone(
            "dropoff", dropoff_location, total_miles, DROPOFF_HOURS, "Dropoff - 1hr"
        )
    )
    return sorted(stops, key=lambda stop: stop.miles_from_start)


# Return a fresh day structure used while building a day's segments.
# The returned dict contains keys: `date`, `day_number`, `segments`,
# `remarks`, and `totals` initialized to zero.
def _new_day(active_date: date, day_number: int) -> dict:
    return {
        "date": active_date.isoformat(),
        "day_number": day_number,
        "total_miles_today": 0,
        "segments": [],
        "remarks": [],
        "totals": {
            "off_duty": 0.0,
            "sleeper_berth": 0.0,
            "driving": 0.0,
            "on_duty_not_driving": 0.0,
        },
    }


# Add or extend a time segment on `day` and record a remark.
# - Merges with the previous segment when status and label match.
# - Appends a remark like "HH:MM - Location (Label)" for new segments.
# - Updates `totals` and increments `total_miles_today` for driving.
def _add_segment(
    day: dict, status: DutyStatus, start: float, end: float, label: str, location: str
) -> None:
    start = round(max(0.0, min(24.0, start)), 4)
    end = round(max(0.0, min(24.0, end)), 4)
    if end <= start:
        return
    if (
        day["segments"]
        and day["segments"][-1]["status"] == status
        and day["segments"][-1]["label"] == label
    ):
        day["segments"][-1]["end_hour"] = end
    else:
        day["segments"].append(
            {
                "status": status,
                "start_hour": start,
                "end_hour": end,
                "label": label,
            }
        )
        day["remarks"].append(f"{_format_time(start)} - {location} ({label})")
    hours = end - start
    day["totals"][status] = round(day["totals"][status] + hours, 4)
    if status == "driving":
        day["total_miles_today"] = round(
            day["total_miles_today"] + hours * AVERAGE_SPEED_MPH
        )


# Helper to add a short on-duty (not driving) event and return end time.
# Clamps the end time to 24.0 and delegates to _add_segment.
def _add_on_duty_event(
    day: dict, start: float, duration: float, label: str, location: str
) -> float:
    end = min(24.0, start + duration)
    _add_segment(day, "on_duty_not_driving", start, end, label, location)
    return end


# Close out any remaining hours in the day as off-duty (Rest).
# The `location` is used when appending the final Rest remark so it
# accurately describes where the driver stopped for the day.
def _finish_day(day: dict, current_time: float, location: str) -> None:
    if current_time < 24.0:
        _add_segment(day, "off_duty", current_time, 24.0, "Rest", location)


# Normalize totals, correct rounding gaps, and validate 24-hour total.
# Rounds totals to 2 decimal places and, if rounding creates a small
# gap, applies it to the last off-duty segment so the day sums to 24h.
def _finalize_day(day: dict) -> dict:
    rounded_total = 0.0
    for status in day["totals"]:
        day["totals"][status] = round(day["totals"][status], 2)
        rounded_total += day["totals"][status]
    diff = round(24.0 - rounded_total, 2)
    if diff and day["segments"]:
        day["totals"]["off_duty"] = round(day["totals"]["off_duty"] + diff, 2)
        for segment in reversed(day["segments"]):
            if segment["status"] == "off_duty":
                segment["end_hour"] = round(segment["end_hour"] + diff, 2)
                break
    if not isclose(sum(day["totals"].values()), 24.0, abs_tol=0.01):
        raise ValueError("Generated day does not total 24 hours.")
    return day


# Insert a 34-hour restart sequence into the logs.
# Closes the current day, records a restart remark, then appends a
# full restart day (24h off-duty). Returns (new_active_date, new_index,
# reset_cycle_hours).
def _append_restart(
    logs: list[dict], current_day: dict, active_date: date, day_index: int
) -> tuple[date, int, float]:
    _finish_day(
        current_day,
        current_day["segments"][-1]["end_hour"] if current_day["segments"] else 0.0,
        "Restart location",
    )
    current_day["remarks"].append(
        "34-hour restart scheduled because the 70-hour cycle was exhausted."
    )
    logs.append(_finalize_day(current_day))

    restart_day = _new_day(active_date + timedelta(days=1), day_index + 1)
    _add_segment(
        restart_day, "off_duty", 0.0, 24.0, "34-hour restart", "Restart location"
    )
    restart_day["remarks"].append("34-hour restart continues; no driving scheduled.")
    logs.append(_finalize_day(restart_day))
    return active_date + timedelta(days=2), day_index + 1, CYCLE_LIMIT_HOURS


def _nearest_location(stops: list[StopMilestone], fallback: str) -> str:
    # Return the next stop's location when available, otherwise use fallback
    return stops[0].location if stops else fallback


# Format a decimal hour value as a zero-padded 'HH:MM' string.
# Times equal to 24.0 are returned as '24:00'.
def _format_time(hour: float) -> str:
    total_minutes = int(round(hour * 60))
    total_minutes = min(total_minutes, 24 * 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours == 24:
        return "24:00"
    return f"{hours:02d}:{minutes:02d}"
