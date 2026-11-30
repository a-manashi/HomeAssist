import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthBootstrap } from '@/components/AuthBootstrap'
import { ProtectedRoute } from '@/components/ProtectedRoute'
import { AdminLayout } from '@/components/layout/AdminLayout'
import { AccessDeniedPage } from '@/pages/AccessDeniedPage'
import { DashboardPage } from '@/pages/DashboardPage'
import { LoginPage } from '@/pages/LoginPage'
import { NotFoundPage } from '@/pages/NotFoundPage'
import { OtpPage } from '@/pages/OtpPage'
import { UserDetailPage } from '@/pages/UserDetailPage'
import { UsersPage } from '@/pages/UsersPage'
import { AddonsPage } from '@/pages/catalog/AddonsPage'
import { AreasPage } from '@/pages/catalog/AreasPage'
import { CategoriesPage } from '@/pages/catalog/CategoriesPage'
import { PricingPage } from '@/pages/catalog/PricingPage'
import { ServiceEditPage } from '@/pages/catalog/ServiceEditPage'
import { ServicesPage } from '@/pages/catalog/ServicesPage'
import { SubcategoriesPage } from '@/pages/catalog/SubcategoriesPage'

export default function App() {
  return (
    <AuthBootstrap>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/otp" element={<OtpPage />} />
          <Route path="/access-denied" element={<AccessDeniedPage />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<AdminLayout />}>
              <Route index element={<DashboardPage />} />
              <Route path="/users" element={<UsersPage />} />
              <Route path="/users/:userId" element={<UserDetailPage />} />
              <Route path="/catalog/categories" element={<CategoriesPage />} />
              <Route
                path="/catalog/subcategories"
                element={<SubcategoriesPage />}
              />
              <Route path="/catalog/services" element={<ServicesPage />} />
              <Route
                path="/catalog/services/:serviceId"
                element={<ServiceEditPage />}
              />
              <Route path="/catalog/pricing" element={<PricingPage />} />
              <Route path="/catalog/addons" element={<AddonsPage />} />
              <Route path="/catalog/areas" element={<AreasPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthBootstrap>
  )
}
