import {
  MapPin,
  ExternalLink,
} from 'lucide-react'

import MapView from './MapView'

import {
  isValidCoordinates,
  formatCoordinates,
} from '../../types/location'

interface ComplaintLocationProps {
  address: string
  latitude?: number | null
  longitude?: number | null
}

export default function ComplaintLocation({
  address,
  latitude,
  longitude,
}: ComplaintLocationProps) {
  const coordinates =
    typeof latitude === 'number' &&
    typeof longitude === 'number' &&
    isValidCoordinates(latitude, longitude)
      ? { latitude, longitude }
      : null

  const externalMapUrl = coordinates
    ? (
        'https://www.openstreetmap.org/' +
        `?mlat=${coordinates.latitude}` +
        `&mlon=${coordinates.longitude}` +
        `#map=17/${coordinates.latitude}` +
        `/${coordinates.longitude}`
      )
    : null

  return (
    <div className="complaint-location">
      <div className="location-heading">
        <MapPin size={20} />
        <h3>Location</h3>
      </div>

      <p className="complaint-location-address">
        {address}
      </p>

      {coordinates ? (
        <>
          <MapView coordinates={coordinates} />

          <div className="complaint-location-footer">
            <small>
              {formatCoordinates(coordinates)}
            </small>

            <a
              className="admin-view-link"
              href={externalMapUrl ?? undefined}
              target="_blank"
              rel="noopener noreferrer"
            >
              <ExternalLink size={16} />
              Open Map
            </a>
          </div>
        </>
      ) : (
        <p className="muted-text location-unavailable">
          No map coordinates were provided
          for this complaint.
        </p>
      )}
    </div>
  )
}