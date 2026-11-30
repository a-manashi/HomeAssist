import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthBootstrap } from '@/components/AuthBootstrap'
import { ProtectedRoute } from '@/components/ProtectedRoute'
import { AppLayout } from '@/components/layout/AppLayout'
import { AccessDeniedPage } from '@/pages/AccessDeniedPage'
import { AddressesPage } from '@/pages/AddressesPage'
import { HomePage } from '@/pages/HomePage'
import { LoginPage } from '@/pages/LoginPage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { OtpPage } from '@/pages/OtpPage'
import { ProfilePage } from '@/pages/ProfilePage'

export default function App() {
  return (
    <AuthBootstrap>
      <BrowserRouter>
        <Routes>
          <Route element={<AppLayout />}>
            <Route index element={<HomePage />} />
            <Route path="/home" element={<Navigate to="/" replace />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/otp" element={<OtpPage />} />
            <Route path="/access-denied" element={<AccessDeniedPage />} />
            <Route element={<ProtectedRoute requiredRoles={['CUSTOMER']} />}>
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/addresses" element={<AddressesPage />} />
            </Route>
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthBootstrap>
  )
}
