import { Routes, Route } from 'react-router-dom'

import PublicLayout from './layouts/PublicLayout'
import AdminLayout from './layouts/AdminLayout'

import ProtectedRoute from './components/ProtectedRoute'

import AssistantPage from './pages/AssistantPage'
import HomePage from './pages/HomePage'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'

import AdminAnalytics from './pages/admin/AdminAnalytics'
import OfficerLayout from './layouts/OfficerLayout'

import OfficerDashboard from './pages/officer/OfficerDashboard'
import OfficerComplaints from './pages/officer/OfficerComplaints'
import OfficerComplaintDetails from './pages/officer/OfficerComplaintDetails'

import AdminComplaints from './pages/admin/AdminComplaints'
import AdminComplaintDetails from './pages/admin/AdminComplaintDetails'
import NotificationsPage from './pages/NotificationsPage'

import ComplaintsPage from './pages/ComplaintsPage'
import CreateComplaintPage from './pages/CreateComplaintPage'
import ComplaintDetailsPage from './pages/ComplaintDetailsPage'

import ChatbotPage from './pages/ChatbotPage'
import NotFoundPage from './pages/NotFoundPage'

import AdminDashboard from './pages/admin/AdminDashboard'
import AdminUsers from './pages/admin/AdminUsers'
import AdminDepartments from './pages/admin/AdminDepartments'
import CreateOfficer from './pages/admin/CreateOfficer'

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
  element={
    <ProtectedRoute
      roles={['citizen', 'admin', 'officer']}
    />
  }
>
  <Route
    path="/notifications"
    element={<NotificationsPage />}
  />
</Route>
          <Route
            path="/chatbot"
            element={<ChatbotPage />}
          />
          <Route
  path="/assistant"
  element={<AssistantPage />}
/>
        </Route>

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

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}