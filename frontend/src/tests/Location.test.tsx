// @vitest-environment jsdom

import {
  afterEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import {
  useState,
} from 'react'

import LocationPicker from
  '../components/maps/LocationPicker'

import ComplaintLocation from
  '../components/maps/ComplaintLocation'

import type {
  Coordinates,
} from '../types/location'

import {
  isValidCoordinates,
  normalizeCoordinates,
  formatCoordinates,
} from '../types/location'

const exampleCoordinates: Coordinates = {
  latitude: 12.9716,
  longitude: 77.5946,
}

vi.mock(
  '../components/maps/MapView',
  () => ({
    default: ({
      coordinates,
      onSelect,
    }: {
      coordinates: Coordinates | null
      onSelect?: (
        coordinates: Coordinates,
      ) => void
    }) => (
      <div data-testid="mock-map">
        {coordinates && (
          <span>
            Map marker displayed
          </span>
        )}

        {onSelect && (
          <button
            type="button"
            onClick={() =>
              onSelect({
                latitude: 12.9716,
                longitude: 77.5946,
              })
            }
          >
            Select Map Location
          </button>
        )}
      </div>
    ),
  }),
)

const originalGeolocation =
  Object.getOwnPropertyDescriptor(
    navigator,
    'geolocation',
  )

function mockGeolocation(
  implementation: (
    success: PositionCallback,
    error?: PositionErrorCallback | null,
  ) => void,
) {
  const getCurrentPosition =
    vi.fn(implementation)

  Object.defineProperty(
    navigator,
    'geolocation',
    {
      configurable: true,
      value: {
        getCurrentPosition,
      },
    },
  )

  return getCurrentPosition
}

function makePosition(
  coordinates: Coordinates,
): GeolocationPosition {
  return {
    coords: {
      ...coordinates,
      accuracy: 10,
      altitude: null,
      altitudeAccuracy: null,
      heading: null,
      speed: null,
    },
    timestamp: Date.now(),
  } as GeolocationPosition
}

function makePositionError(
  code: number,
): GeolocationPositionError {
  return {
    code,
    message: 'Location unavailable',
    PERMISSION_DENIED: 1,
    POSITION_UNAVAILABLE: 2,
    TIMEOUT: 3,
  }
}

function PickerHarness() {
  const [coordinates, setCoordinates] =
    useState<Coordinates | null>(null)

  return (
    <LocationPicker
      coordinates={coordinates}
      onChange={setCoordinates}
    />
  )
}

function enterCoordinates(
  latitude: string,
  longitude: string,
) {
  fireEvent.change(
    screen.getByLabelText('Latitude'),
    {
      target: { value: latitude },
    },
  )

  fireEvent.change(
    screen.getByLabelText('Longitude'),
    {
      target: { value: longitude },
    },
  )

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Apply Coordinates',
    }),
  )
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()

  if (originalGeolocation) {
    Object.defineProperty(
      navigator,
      'geolocation',
      originalGeolocation,
    )
  } else {
    Reflect.deleteProperty(
      navigator,
      'geolocation',
    )
  }
})

describe('Coordinate validation', () => {
  it('accepts valid coordinates', () => {
    expect(
      isValidCoordinates(
        12.9716,
        77.5946,
      ),
    ).toBe(true)
  })

  it('accepts zero coordinates', () => {
    expect(
      isValidCoordinates(0, 0),
    ).toBe(true)
  })

  it('rejects invalid latitude', () => {
    expect(
      isValidCoordinates(91, 77),
    ).toBe(false)
  })

  it('rejects invalid longitude', () => {
    expect(
      isValidCoordinates(12, 181),
    ).toBe(false)
  })

  it('rejects non-finite coordinates', () => {
    expect(
      isValidCoordinates(NaN, 77),
    ).toBe(false)

    expect(
      isValidCoordinates(12, Infinity),
    ).toBe(false)
  })

  it('rejects missing coordinates', () => {
    expect(
      isValidCoordinates(null, 77),
    ).toBe(false)

    expect(
      isValidCoordinates(12, undefined),
    ).toBe(false)
  })

  it('rounds coordinates to six decimals', () => {
    expect(
      normalizeCoordinates(
        12.971612345,
        77.594612345,
      ),
    ).toEqual({
      latitude: 12.971612,
      longitude: 77.594612,
    })
  })

  it('formats coordinates consistently', () => {
    expect(
      formatCoordinates(
        exampleCoordinates,
      ),
    ).toBe(
      '12.971600, 77.594600',
    )
  })
})

describe('Complaint location picker', () => {
  it('does not automatically select a location', () => {
    const onChange = vi.fn()

    render(
      <LocationPicker
        coordinates={null}
        onChange={onChange}
      />,
    )

    expect(
      onChange,
    ).not.toHaveBeenCalled()

    expect(
      screen.getByText(
        /no geographical location selected/i,
      ),
    ).toBeInTheDocument()
  })

  it('accepts a manually selected map location', () => {
    render(<PickerHarness />)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Select Map Location',
      }),
    )

    expect(
      screen.getByText('Location selected'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        '12.971600, 77.594600',
      ),
    ).toBeInTheDocument()
  })

  it('accepts manually entered coordinates', () => {
    render(<PickerHarness />)

    enterCoordinates(
      '12.9716',
      '77.5946',
    )

    expect(
      screen.getByText('Location selected'),
    ).toBeInTheDocument()
  })

  it('rejects invalid manual coordinates', () => {
    const onChange = vi.fn()

    render(
      <LocationPicker
        coordinates={null}
        onChange={onChange}
      />,
    )

    enterCoordinates('100', '77')

    expect(
      screen.getByRole('alert'),
    ).toHaveTextContent(
      'Enter valid latitude and longitude values.',
    )

    expect(
      onChange,
    ).not.toHaveBeenCalled()
  })

  it('rejects incomplete coordinate pairs', () => {
    render(<PickerHarness />)

    enterCoordinates('12.9716', '')

    expect(
      screen.getByRole('alert'),
    ).toBeInTheDocument()

    expect(
      screen.queryByText(
        'Location selected',
      ),
    ).not.toBeInTheDocument()
  })

  it('clears a selected location', () => {
    render(<PickerHarness />)

    enterCoordinates(
      '12.9716',
      '77.5946',
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Clear Location',
      }),
    )

    expect(
      screen.queryByText(
        'Location selected',
      ),
    ).not.toBeInTheDocument()

    expect(
      screen.getByLabelText('Latitude'),
    ).toHaveValue('')

    expect(
      screen.getByLabelText('Longitude'),
    ).toHaveValue('')
  })

  it('retrieves location after explicit user action', () => {
    const getCurrentPosition =
      mockGeolocation((success) => {
        success(
          makePosition(
            exampleCoordinates,
          ),
        )
      })

    render(<PickerHarness />)

    expect(
      getCurrentPosition,
    ).not.toHaveBeenCalled()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Use My Location',
      }),
    )

    expect(
      getCurrentPosition,
    ).toHaveBeenCalledTimes(1)

    expect(
      screen.getByText(
        'Location selected',
      ),
    ).toBeInTheDocument()
  })

  it('handles denied location permission', () => {
    mockGeolocation((_success, error) => {
      error?.(
        makePositionError(1),
      )
    })

    render(<PickerHarness />)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Use My Location',
      }),
    )

    expect(
      screen.getByRole('alert'),
    ).toHaveTextContent(
      'Location permission was denied.',
    )
  })

  it('handles location request timeout', () => {
    mockGeolocation((_success, error) => {
      error?.(
        makePositionError(3),
      )
    })

    render(<PickerHarness />)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Use My Location',
      }),
    )

    expect(
      screen.getByRole('alert'),
    ).toHaveTextContent(
      'Location request timed out.',
    )
  })

  it('ignores GPS results after location is cleared', () => {
    let pendingCallback:
      PositionCallback | undefined

    mockGeolocation((success) => {
      pendingCallback = success
    })

    render(<PickerHarness />)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Use My Location',
      }),
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Clear Location',
      }),
    )

    act(() => {
      pendingCallback?.(
        makePosition(
          exampleCoordinates,
        ),
      )
    })

    expect(
      screen.queryByText(
        'Location selected',
      ),
    ).not.toBeInTheDocument()
  })
})

describe('Read-only complaint location', () => {
  it('displays saved coordinates and map', () => {
    render(
      <ComplaintLocation
        address="Example Main Road"
        latitude={12.9716}
        longitude={77.5946}
      />,
    )

    expect(
      screen.getByText(
        'Example Main Road',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByTestId('mock-map'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'Map marker displayed',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('link', {
        name: 'Open Map',
      }),
    ).toHaveAttribute(
      'href',
      expect.stringContaining(
        'openstreetmap.org',
      ),
    )
  })

  it('supports older complaints without coordinates', () => {
    render(
      <ComplaintLocation
        address="Example Main Road"
        latitude={null}
        longitude={null}
      />,
    )

    expect(
      screen.getByText(
        'Example Main Road',
      ),
    ).toBeInTheDocument()

    expect(
      screen.queryByTestId('mock-map'),
    ).not.toBeInTheDocument()

    expect(
      screen.getByText(
        /no map coordinates were provided/i,
      ),
    ).toBeInTheDocument()
  })
})