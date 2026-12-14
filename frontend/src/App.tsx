import { Routes, Route } from 'react-router-dom'

import PublicLayout from './layouts/PublicLayout'
import ProtectedRoute from './components/ProtectedRoute'

import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'

import ComplaintsPage from './pages/ComplaintsPage'
import CreateComplaintPage from './pages/CreateComplaintPage'
import ComplaintDetailsPage from './pages/ComplaintDetailsPage'

import PlaceholderPage from './pages/PlaceholderPage'
import NotFoundPage from './pages/NotFoundPage'

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<HomePage />} />

        <Route
          path="/login"
          element={<LoginPage />}
        />

        <Route
          path="/register"
          element={<RegisterPage />}
        />

        <Route element={<ProtectedRoute />}>
          <Route
            path="/dashboard"
            element={<DashboardPage />}
          />
        </Route>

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
            element={
              <PlaceholderPage
                title="AI Assistant"
                description="Get help registering and tracking complaints."
              />
            }
          />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}