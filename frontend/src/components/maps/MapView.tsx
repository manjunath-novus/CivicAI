import { useEffect } from 'react'

import {
  MapContainer,
  TileLayer,
  CircleMarker,
  useMap,
  useMapEvents,
} from 'react-leaflet'

import type {
  Coordinates,
} from '../../types/location'

import {
  DEFAULT_MAP_CENTER,
  normalizeCoordinates,
} from '../../types/location'

import 'leaflet/dist/leaflet.css'

interface MapViewProps {
  coordinates: Coordinates | null
  onSelect?: (coordinates: Coordinates) => void
}

function MapEvents({
  onSelect,
}: {
  onSelect?: (coordinates: Coordinates) => void
}) {
  useMapEvents({
    click(event) {
      if (!onSelect) return

      onSelect(
        normalizeCoordinates(
          event.latlng.lat,
          event.latlng.wrap().lng,
        ),
      )
    },
  })

  return null
}

function MapPosition({
  coordinates,
}: {
  coordinates: Coordinates | null
}) {
  const map = useMap()

  const latitude = coordinates?.latitude
  const longitude = coordinates?.longitude

  useEffect(() => {
    if (
      latitude !== undefined &&
      longitude !== undefined
    ) {
      map.setView(
        [latitude, longitude],
        Math.max(map.getZoom(), 15),
      )
    }
  }, [map, latitude, longitude])

  return null
}

export default function MapView({
  coordinates,
  onSelect,
}: MapViewProps) {
  const center =
    coordinates ?? DEFAULT_MAP_CENTER

  return (
    <div
      className="map-view"
      role="region"
      aria-label="Complaint location map"
    >
      <MapContainer
        center={[
          center.latitude,
          center.longitude,
        ]}
        zoom={coordinates ? 15 : 7}
        minZoom={3}
        maxZoom={19}
        scrollWheelZoom={false}
        className="leaflet-map"
      >
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          maxZoom={19}
        />

        <MapEvents onSelect={onSelect} />

        <MapPosition coordinates={coordinates} />

        {coordinates && (
          <CircleMarker
            center={[
              coordinates.latitude,
              coordinates.longitude,
            ]}
            radius={10}
            pathOptions={{
              color: '#ffffff',
              weight: 3,
              fillColor: '#0f766e',
              fillOpacity: 1,
            }}
          />
        )}
      </MapContainer>
    </div>
  )
}