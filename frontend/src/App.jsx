import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import PublicOnlyRoute from "./components/PublicOnlyRoute";
import { AuthProvider } from "./context/AuthContext";
import { LanguageProvider } from "./context/LanguageContext";
import AdminDocumentVerificationPage from "./pages/AdminDocumentVerificationPage";
import AdminManagementPage from "./pages/AdminManagementPage";
import AdminTrackingPage from "./pages/AdminTrackingPage";
import ApplicationBuilderPage from "./pages/ApplicationBuilderPage";
import ApplicationHistoryPage from "./pages/ApplicationHistoryPage";
import ApplicationPreviewPage from "./pages/ApplicationPreviewPage";
import ApplicationSubmissionDashboardPage from "./pages/ApplicationSubmissionDashboardPage";
import ApplicationTrackingDashboardPage from "./pages/ApplicationTrackingDashboardPage";
import AssessmentHistoryPage from "./pages/AssessmentHistoryPage";
import DashboardPage from "./pages/DashboardPage";
import DocumentDetailsPage from "./pages/DocumentDetailsPage";
import EligibilityAssessmentPage from "./pages/EligibilityAssessmentPage";
import EligibilityCheckerPage from "./pages/EligibilityCheckerPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import MyDocumentsPage from "./pages/MyDocumentsPage";
import NotificationsPage from "./pages/NotificationsPage";
import ProfileWizardPage from "./pages/ProfileWizardPage";
import RegisterPage from "./pages/RegisterPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import SchemeDetailsPage from "./pages/SchemeDetailsPage";
import SchemeDiscoveryPage from "./pages/SchemeDiscoveryPage";
import SchemeDocumentChecklistPage from "./pages/SchemeDocumentChecklistPage";
import TrackedApplicationDetailsPage from "./pages/TrackedApplicationDetailsPage";
import UploadDocumentPage from "./pages/UploadDocumentPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route
        path="/register"
        element={
          <PublicOnlyRoute>
            <RegisterPage />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/login"
        element={
          <PublicOnlyRoute>
            <LoginPage />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/forgot-password"
        element={
          <PublicOnlyRoute>
            <ForgotPasswordPage />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/reset-password"
        element={
          <PublicOnlyRoute>
            <ResetPasswordPage />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile/edit"
        element={
          <ProtectedRoute>
            <ProfileWizardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/discover"
        element={
          <ProtectedRoute>
            <SchemeDiscoveryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/schemes/:schemeId"
        element={
          <ProtectedRoute>
            <SchemeDetailsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/schemes/:schemeId/documents"
        element={
          <ProtectedRoute>
            <SchemeDocumentChecklistPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents"
        element={
          <ProtectedRoute>
            <MyDocumentsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents/upload"
        element={
          <ProtectedRoute>
            <UploadDocumentPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents/:documentId"
        element={
          <ProtectedRoute>
            <DocumentDetailsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents/:documentId/replace"
        element={
          <ProtectedRoute>
            <UploadDocumentPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/applications"
        element={
          <ProtectedRoute>
            <ApplicationHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/schemes/:schemeId/apply"
        element={
          <ProtectedRoute>
            <ApplicationBuilderPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/applications/:applicationId"
        element={
          <ProtectedRoute>
            <ApplicationBuilderPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/applications/:applicationId/preview"
        element={
          <ProtectedRoute>
            <ApplicationPreviewPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/submission"
        element={
          <ProtectedRoute>
            <ApplicationSubmissionDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/submission/:applicationId"
        element={
          <ProtectedRoute>
            <ApplicationSubmissionDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/tracking"
        element={
          <ProtectedRoute>
            <ApplicationTrackingDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/tracking/:applicationId"
        element={
          <ProtectedRoute>
            <TrackedApplicationDetailsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/notifications"
        element={
          <ProtectedRoute>
            <NotificationsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            <AdminManagementPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/management"
        element={
          <ProtectedRoute>
            <AdminManagementPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/tracking"
        element={
          <ProtectedRoute>
            <AdminTrackingPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/documents"
        element={
          <ProtectedRoute>
            <AdminDocumentVerificationPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/eligibility/check/:schemeId"
        element={
          <ProtectedRoute>
            <EligibilityCheckerPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/eligibility/assessments/:assessmentId"
        element={
          <ProtectedRoute>
            <EligibilityAssessmentPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/eligibility/history"
        element={
          <ProtectedRoute>
            <AssessmentHistoryPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <LanguageProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </LanguageProvider>
    </BrowserRouter>
  );
}
