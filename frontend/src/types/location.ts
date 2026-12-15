export interface Coordinates {
  latitude: number
  longitude: number
}

export const DEFAULT_MAP_CENTER: Coordinates = {
  latitude: 15.3173,
  longitude: 75.7139,
}

export function isValidCoordinates(
  latitude: unknown,
  longitude: unknown,
): boolean {
  return (
    typeof latitude === 'number' &&
    typeof longitude === 'number' &&
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    latitude >= -90 &&
    latitude <= 90 &&
    longitude >= -180 &&
    longitude <= 180
  )
}

export function normalizeCoordinates(
  latitude: number,
  longitude: number,
): Coordinates {
  if (!isValidCoordinates(latitude, longitude)) {
    throw new Error('Invalid geographical coordinates.')
  }

  return {
    latitude: Number(latitude.toFixed(6)),
    longitude: Number(longitude.toFixed(6)),
  }
}

export function formatCoordinates(
  coordinates: Coordinates,
): string {
  return (
    `${coordinates.latitude.toFixed(6)}, ` +
    `${coordinates.longitude.toFixed(6)}`
  )
}