import { lazy, Suspense } from 'react'

import { Routes, Route } from 'react-router-dom'

// ==========================================
// LAYOUTS
// ==========================================

import PublicLayout from './layouts/PublicLayout'
import AdminLayout from './layouts/AdminLayout'
import OfficerLayout from './layouts/OfficerLayout'

// ==========================================
// AUTHENTICATION
// ==========================================

import ProtectedRoute from './components/ProtectedRoute'

// ==========================================
// EAGERLY LOADED PUBLIC PAGES
// ==========================================

import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import NotFoundPage from './pages/NotFoundPage'

// ==========================================
// LAZY LOADED CITIZEN PAGES
// ==========================================

const DashboardPage = lazy(
  () => import('./pages/DashboardPage'),
)

const ComplaintsPage = lazy(
  () => import('./pages/ComplaintsPage'),
)

const CreateComplaintPage = lazy(
  () => import('./pages/CreateComplaintPage'),
)

const ComplaintDetailsPage = lazy(
  () => import('./pages/ComplaintDetailsPage'),
)

const ChatbotPage = lazy(
  () => import('./pages/ChatbotPage'),
)

const AssistantPage = lazy(
  () => import('./pages/AssistantPage'),
)

const NotificationsPage = lazy(
  () => import('./pages/NotificationsPage'),
)

// ==========================================
// LAZY LOADED ADMINISTRATOR PAGES
// ==========================================

const AdminDashboard = lazy(
  () => import('./pages/admin/AdminDashboard'),
)

const AdminUsers = lazy(
  () => import('./pages/admin/AdminUsers'),
)

const AdminDepartments = lazy(
  () => import('./pages/admin/AdminDepartments'),
)

const CreateOfficer = lazy(
  () => import('./pages/admin/CreateOfficer'),
)

const AdminComplaints = lazy(
  () => import('./pages/admin/AdminComplaints'),
)

const AdminComplaintDetails = lazy(
  () => import('./pages/admin/AdminComplaintDetails'),
)

const AdminAnalytics = lazy(
  () => import('./pages/admin/AdminAnalytics'),
)

// ==========================================
// LAZY LOADED OFFICER PAGES
// ==========================================

const OfficerDashboard = lazy(
  () => import('./pages/officer/OfficerDashboard'),
)

const OfficerComplaints = lazy(
  () => import('./pages/officer/OfficerComplaints'),
)

const OfficerComplaintDetails = lazy(
  () => import('./pages/officer/OfficerComplaintDetails'),
)

// ==========================================
// ROUTE LOADING FALLBACK
// ==========================================

function RouteLoading() {
  return (
    <section
      role="status"
      aria-live="polite"
      aria-busy="true"
      style={{
        minHeight: '50vh',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '12px',
        padding: '24px',
        textAlign: 'center',
      }}
    >
      <h2>Loading CivicAI...</h2>

      <p>
        Please wait while the requested page loads.
      </p>
    </section>
  )
}

// ==========================================
// APPLICATION ROUTES
// ==========================================

export default function App() {
  return (
    <Suspense fallback={<RouteLoading />}>
      <Routes>
        <Route element={<PublicLayout />}>

          {/* PUBLIC ROUTES */}

          <Route
            index
            element={<HomePage />}
          />

          <Route
            path="/login"
            element={<LoginPage />}
          />

          <Route
            path="/register"
            element={<RegisterPage />}
          />

          {/* CITIZEN PROTECTED ROUTES */}

          <Route
            element={
              <ProtectedRoute roles={['citizen']} />
            }
          >

            <Route
              path="/complaints"
              element={<ComplaintsPage />}
            />

            <Route
              path="/complaints/new"
              element={<CreateComplaintPage />}
            />

            <Route
              path="/complaints/:id"
              element={<ComplaintDetailsPage />}
            />

            <Route
              path="/chatbot"
              element={<ChatbotPage />}
            />

            <Route
              path="/assistant"
              element={<AssistantPage />}
            />
          </Route>
          {/* SHARED AUTHENTICATED ROUTES */}
          <Route
            element={
              <ProtectedRoute
                roles={[
                  'citizen',
                  'admin',
                  'officer',
                ]}
              />
            }
          >
            <Route
              path="/dashboard"
              element={<DashboardPage />}
            />

            <Route
              path="/notifications"
              element={<NotificationsPage />}
            />
          </Route>

<Route
  element={
    <ProtectedRoute
      roles={[
        'citizen',
        'admin',
        'officer',
      ]}
    />
  }
>
  <Route
    path="/dashboard"
    element={<DashboardPage />}
  />

  <Route
    path="/notifications"
    element={<NotificationsPage />}
  />
</Route>

          {/* ADMINISTRATOR PROTECTED ROUTES */}

          <Route
            element={
              <ProtectedRoute roles={['admin']} />
            }
          >
            <Route
              path="/admin"
              element={<AdminLayout />}
            >
              <Route
                index
                element={<AdminDashboard />}
              />

              <Route
                path="analytics"
                element={<AdminAnalytics />}
              />

              <Route
                path="users"
                element={<AdminUsers />}
              />

              <Route
                path="departments"
                element={<AdminDepartments />}
              />

              <Route
                path="officers/new"
                element={<CreateOfficer />}
              />

              <Route
                path="complaints"
                element={<AdminComplaints />}
              />

              <Route
                path="complaints/:id"
                element={<AdminComplaintDetails />}
              />
            </Route>
          </Route>

          {/* MUNICIPAL OFFICER PROTECTED ROUTES */}

          <Route
            element={
              <ProtectedRoute roles={['officer']} />
            }
          >
            <Route
              path="/officer"
              element={<OfficerLayout />}
            >
              <Route
                index
                element={<OfficerDashboard />}
              />

              <Route
                path="complaints"
                element={<OfficerComplaints />}
              />

              <Route
                path="complaints/:id"
                element={<OfficerComplaintDetails />}
              />
            </Route>
          </Route>

          {/* FALLBACK ROUTE */}

          <Route
            path="*"
            element={<NotFoundPage />}
          />
        </Route>
      </Routes>
    </Suspense>
  )
}