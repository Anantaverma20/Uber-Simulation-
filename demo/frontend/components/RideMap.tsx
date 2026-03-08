"use client";

import { useEffect, useRef, useMemo } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { PickupDropoff } from "@/app/types";

interface RideMapProps {
  pickup: PickupDropoff;
  dropoff: PickupDropoff;
  progress: number; // 0..1, car position from pickup to dropoff
  className?: string;
}

// Fix default marker icons in Leaflet with webpack/Next
const defaultIcon = L.icon({
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});
L.Marker.prototype.options.icon = defaultIcon;

export default function RideMap({
  pickup,
  dropoff,
  progress,
  className = "",
}: RideMapProps) {
  const mapRef = useRef<L.Map | null>(null);
  const carMarkerRef = useRef<L.Marker | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const carLatLng = useMemo(() => {
    const lat = pickup.lat + (dropoff.lat - pickup.lat) * progress;
    const lon = pickup.lon + (dropoff.lon - pickup.lon) * progress;
    return L.latLng(lat, lon);
  }, [pickup, dropoff, progress]);

  useEffect(() => {
    if (!containerRef.current) return;
    const map = L.map(containerRef.current).setView(
      [(pickup.lat + dropoff.lat) / 2, (pickup.lon + dropoff.lon) / 2],
      13
    );
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "© OpenStreetMap",
    }).addTo(map);

    L.marker([pickup.lat, pickup.lon])
      .addTo(map)
      .bindPopup("Pickup");
    L.marker([dropoff.lat, dropoff.lon])
      .addTo(map)
      .bindPopup("Dropoff");

    const carIcon = L.divIcon({
      className: "car-marker",
      html: `<div style="
        width:28px;height:28px;background:#000;
        border-radius:50%;border:3px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,0.4);
        display:flex;align-items:center;justify-content:center;color:#fff;font-size:14px;
      ">🚗</div>`,
      iconSize: [28, 28],
      iconAnchor: [14, 14],
    });
    const carMarker = L.marker(carLatLng, { icon: carIcon }).addTo(map);
    carMarkerRef.current = carMarker;
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
      carMarkerRef.current = null;
    };
  }, [pickup.lat, pickup.lon, dropoff.lat, dropoff.lon]);

  useEffect(() => {
    if (carMarkerRef.current) {
      carMarkerRef.current.setLatLng(carLatLng);
    }
  }, [carLatLng]);

  return <div ref={containerRef} className={`h-full w-full min-h-[300px] ${className}`} />;
}
