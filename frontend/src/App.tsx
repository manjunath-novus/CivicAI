import { Routes, Route } from 'react-router-dom'

import PublicLayout from './layouts/PublicLayout'
import HomePage from './pages/HomePage'
import PlaceholderPage from './pages/PlaceholderPage'
import NotFoundPage from './pages/NotFoundPage'

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<HomePage />} />

        <Route
          path="/login"
          element={
            <PlaceholderPage
              title="Sign In"
              description="Access your CivicAI account."
            />
          }
        />

        <Route
          path="/register"
          element={
            <PlaceholderPage
              title="Create an Account"
              description="Register as a CivicAI citizen."
            />
          }
        />

        <Route
          path="/complaints"
          element={
            <PlaceholderPage
              title="My Complaints"
              description="Manage and track your grievances."
            />
          }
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

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}