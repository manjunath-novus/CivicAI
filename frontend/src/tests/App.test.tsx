// @vitest-environment jsdom

import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
} from 'vitest'

import {
  render,
  screen,
  cleanup,
  fireEvent,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import { MemoryRouter } from 'react-router-dom'

import AuthProvider from '../context/AuthProvider'
import App from '../App'

beforeEach(() => sessionStorage.clear())
afterEach(cleanup)

function renderApp(path = '/') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </MemoryRouter>,
  )
}

describe('CivicAI frontend foundation', () => {
  it('renders the landing page', () => {
    renderApp()

    expect(
      screen.getByRole('heading', {
        name: /better cities begin with your voice/i,
      }),
    ).toBeInTheDocument()
  })

  it('displays complaint registration link', () => {
    renderApp()

    expect(
      screen.getByRole('link', {
        name: /report a complaint/i,
      }),
    ).toHaveAttribute('href', '/register')
  })

  it('displays all eight complaint categories', () => {
    renderApp()

    const categories = [
      'Roads & Potholes',
      'Garbage & Waste',
      'Streetlights',
      'Water Supply',
      'Drainage',
      'Sanitation',
      'Public Property',
      'Other Issues',
    ]

    for (const category of categories) {
      expect(
        screen.getByText(category),
      ).toBeInTheDocument()
    }
  })

  it('renders the login route', () => {
    renderApp('/login')

    expect(
      screen.getByRole('heading', { name: 'Sign In' }),
    ).toBeInTheDocument()
  })

  it('renders the registration route', () => {
    renderApp('/register')

    expect(
      screen.getByRole('heading', {
        name: 'Create an Account',
      }),
    ).toBeInTheDocument()
  })

  it('protects the complaints route', () => {
    renderApp('/complaints')

    expect(
      screen.getByRole('heading', { name: 'Sign In' }),
    ).toBeInTheDocument()
  })

  it('protects the chatbot route', () => {
    renderApp('/chatbot')

    expect(
      screen.getByRole('heading', { name: 'Sign In' }),
    ).toBeInTheDocument()
  })

  it('renders the not found page', () => {
    renderApp('/invalid-page')

    expect(
      screen.getByRole('heading', {
        name: 'Page not found',
      }),
    ).toBeInTheDocument()
  })

  it('navigates to registration', () => {
    renderApp()

    fireEvent.click(
      screen.getByRole('link', {
        name: /report a complaint/i,
      }),
    )

    expect(
      screen.getByRole('heading', {
        name: 'Create an Account',
      }),
    ).toBeInTheDocument()
  })

  it('identifies itself as an academic project', () => {
    renderApp()

    expect(
      screen.getByText(
        /not an official government service/i,
      ),
    ).toBeInTheDocument()
  })
})