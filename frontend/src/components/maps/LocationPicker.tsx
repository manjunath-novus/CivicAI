import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  MapPin,
  LocateFixed,
  X,
} from 'lucide-react'

import MapView from './MapView'

import type {
  Coordinates,
} from '../../types/location'

import {
  isValidCoordinates,
  normalizeCoordinates,
  formatCoordinates,
} from '../../types/location'

interface LocationPickerProps {
  coordinates: Coordinates | null
  onChange: (coordinates: Coordinates | null) => void
}

export default function LocationPicker({
  coordinates,
  onChange,
}: LocationPickerProps) {
  const [locating, setLocating] = useState(false)
  const [error, setError] = useState('')

  const [latitudeInput, setLatitudeInput] =
    useState('')

  const [longitudeInput, setLongitudeInput] =
    useState('')

  const requestVersion = useRef(0)

  useEffect(() => {
    return () => {
      requestVersion.current += 1
    }
  }, [])

  function selectCoordinates(
    nextCoordinates: Coordinates,
  ) {
    requestVersion.current += 1

    setLocating(false)
    setError('')

    setLatitudeInput(
      String(nextCoordinates.latitude),
    )

    setLongitudeInput(
      String(nextCoordinates.longitude),
    )

    onChange(nextCoordinates)
  }

  function locateUser() {
    setError('')

    if (!navigator.geolocation) {
      setError(
        'Geolocation is not supported by your browser. ' +
        'Select the location manually on the map.',
      )
      return
    }

    const version = ++requestVersion.current

    setLocating(true)

    navigator.geolocation.getCurrentPosition(
      (position) => {
        if (
          version !== requestVersion.current
        ) {
          return
        }

        const {
          latitude,
          longitude,
        } = position.coords

        if (
          !isValidCoordinates(
            latitude,
            longitude,
          )
        ) {
          setLocating(false)
          setError(
            'Your device returned an invalid location.',
          )
          return
        }

        selectCoordinates(
          normalizeCoordinates(
            latitude,
            longitude,
          ),
        )
      },
      (positionError) => {
        if (
          version !== requestVersion.current
        ) {
          return
        }

        setLocating(false)

        switch (positionError.code) {
          case 1:
            setError(
              'Location permission was denied. ' +
              'Select the location manually.',
            )
            break

          case 2:
            setError(
              'Your current location is unavailable.',
            )
            break

          case 3:
            setError(
              'Location request timed out. Please try again.',
            )
            break

          default:
            setError(
              'Unable to retrieve your current location.',
            )
        }
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 0,
      },
    )
  }

  function applyManualCoordinates() {
    const latitude = Number(latitudeInput)
    const longitude = Number(longitudeInput)

    if (
      !latitudeInput.trim() ||
      !longitudeInput.trim() ||
      !isValidCoordinates(latitude, longitude)
    ) {
      setError(
        'Enter valid latitude and longitude values.',
      )
      return
    }

    selectCoordinates(
      normalizeCoordinates(
        latitude,
        longitude,
      ),
    )
  }

  function clearLocation() {
    requestVersion.current += 1

    setLocating(false)
    setError('')
    setLatitudeInput('')
    setLongitudeInput('')

    onChange(null)
  }

  return (
    <section className="location-picker">
      <div className="location-heading">
        <MapPin size={22} />

        <div>
          <h3>Complaint Location</h3>
          <small>Optional</small>
        </div>
      </div>

      <p className="muted-text">
        Click the map, enter coordinates or use
        your current device location to identify
        the municipal issue.
      </p>

      <div className="location-actions">
        <button
          type="button"
          className="button button-outline"
          disabled={locating}
          onClick={locateUser}
        >
          <LocateFixed size={18} />

          {locating
            ? 'Locating...'
            : 'Use My Location'}
        </button>

        {(coordinates || locating) && (
          <button
            type="button"
            className="button button-outline"
            onClick={clearLocation}
          >
            <X size={17} />
            Clear Location
          </button>
        )}
      </div>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}

      <MapView
        coordinates={coordinates}
        onSelect={selectCoordinates}
      />

      <div className="manual-coordinate-grid">
        <div className="form-field">
          <label htmlFor="location-latitude">
            Latitude
          </label>

          <input
            id="location-latitude"
            inputMode="decimal"
            value={latitudeInput}
            placeholder="e.g. 12.971600"
            onChange={(event) =>
              setLatitudeInput(event.target.value)
            }
          />
        </div>

        <div className="form-field">
          <label htmlFor="location-longitude">
            Longitude
          </label>

          <input
            id="location-longitude"
            inputMode="decimal"
            value={longitudeInput}
            placeholder="e.g. 77.594600"
            onChange={(event) =>
              setLongitudeInput(event.target.value)
            }
          />
        </div>
      </div>

      <button
        type="button"
        className="button button-outline"
        onClick={applyManualCoordinates}
      >
        Apply Coordinates
      </button>

      {coordinates ? (
        <div
          className="selected-location"
          role="status"
        >
          <MapPin size={19} />

          <div>
            <strong>Location selected</strong>

            <small>
              {formatCoordinates(coordinates)}
            </small>
          </div>
        </div>
      ) : (
        <p className="muted-text">
          No geographical location selected.
          You can still submit your complaint.
        </p>
      )}

      <small className="location-privacy-note">
        Device location is requested only when
        you choose Use My Location. Selected
        coordinates are submitted with your
        complaint. Use the location of the issue,
        not an unrelated private address.
        Map tiles are provided by OpenStreetMap.
      </small>
    </section>
  )
}