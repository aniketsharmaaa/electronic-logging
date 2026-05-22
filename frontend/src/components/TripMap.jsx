import { MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from "react-leaflet";
import L from "leaflet";
import React, { useEffect } from "react";

const markerColors = {
  current: "#16a34a",
  pickup: "#f97316",
  dropoff: "#dc2626",
  fuel: "#2563eb",
  rest: "#9ca3af",
  break: "#9ca3af",
};

function makeIcon(type) {
  const color = markerColors[type] || markerColors.rest;
  return L.divIcon({
    className: "",
    html: `<span class="map-pin" style="background:${color}"></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

function FitBounds({ positions }) {
  const map = useMap();

  useEffect(() => {
    if (positions.length > 1) {
      map.fitBounds(positions, { padding: [32, 32] });
    }
  }, [map, positions]);

  return null;
}

function geometryToPositions(geometry) {
  if (!geometry?.coordinates) return [];
  if (geometry.type === "LineString") {
    return geometry.coordinates.map(([lng, lat]) => [lat, lng]);
  }
  return [];
}

export default function TripMap({ trip }) {
  const routePositions = geometryToPositions(trip?.route?.geometry);
  const waypointMarkers = trip?.route?.waypoints?.map((point, index) => ({
    type: index === 0 ? "current" : index === 1 ? "pickup" : "dropoff",
    location: point.label,
    coords: { lat: point.lat, lng: point.lng },
    duration_minutes: index === 1 || index === 2 ? 60 : 0,
    miles_from_start: index === 0 ? 0 : undefined,
    arrival_time: index === 0 ? "Start" : undefined,
  })) || [];
  const stops = trip?.stops || [];
  const markers = [...waypointMarkers, ...stops.filter((stop) => stop.type === "fuel" || stop.type === "rest" || stop.type === "break")];
  const fitPositions = routePositions.length ? routePositions : markers.map((marker) => [marker.coords.lat, marker.coords.lng]);

  return (
    <MapContainer center={[39.5, -98.35]} zoom={4} className="h-full min-h-[420px] w-full">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {routePositions.length > 0 && <Polyline positions={routePositions} pathOptions={{ color: "#f97316", weight: 5 }} />}
      {markers.map((marker, index) => (
        <Marker key={`${marker.type}-${marker.location}-${index}`} position={[marker.coords.lat, marker.coords.lng]} icon={makeIcon(marker.type)}>
          <Popup>
            <div className="space-y-1 text-sm">
              <p className="font-semibold text-navy">{marker.location}</p>
              <p>Type: {marker.type}</p>
              <p>Arrival: {marker.arrival_time || "TBD"}</p>
              <p>Duration: {marker.duration_minutes || 0} min</p>
              {marker.miles_from_start !== undefined && <p>Miles from start: {marker.miles_from_start}</p>}
            </div>
          </Popup>
        </Marker>
      ))}
      <FitBounds positions={fitPositions} />
    </MapContainer>
  );
}
