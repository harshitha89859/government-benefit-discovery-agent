import { Loader2 } from "lucide-react";
import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";

export default function ProtectedRoute({ children }) {
  const { tr } = useLanguage();
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-gov-bg text-gov-navy">
        <Loader2 className="h-8 w-8 animate-spin text-gov-teal" aria-hidden="true" />
        <p className="mt-3 text-sm font-medium text-slate-600">{tr("Verifying your citizen session...")}</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  return children;
}
