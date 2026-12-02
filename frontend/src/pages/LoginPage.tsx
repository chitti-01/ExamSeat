import { useEffect, useState } from "react";
import { Eye, EyeOff, GraduationCap, Lock, ShieldCheck, UserPlus } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/services/apiClient";
import { fetchBootstrapStatus } from "@/services/authService";

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, login, bootstrap } = useAuth();

  const [needsBootstrap, setNeedsBootstrap] = useState(false);
  const [checkingBootstrap, setCheckingBootstrap] = useState(true);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  const clearFieldError = (field: string) => {
    setFieldErrors((prev) => {
      if (!(field in prev)) return prev;
      const next = { ...prev };
      delete next[field];
      return next;
    });
  };

  const fromPath =
    (location.state as { from?: string } | null)?.from && (location.state as { from?: string }).from !== "/login"
      ? (location.state as { from: string }).from
      : "/";

  useEffect(() => {
    if (isAuthenticated) {
      navigate(fromPath, { replace: true });
    }
  }, [fromPath, isAuthenticated, navigate]);

  useEffect(() => {
    let active = true;
    fetchBootstrapStatus()
      .then((res) => {
        if (active) {
          setNeedsBootstrap(res.needs_bootstrap);
        }
      })
      .catch(() => {
        if (active) {
          setNeedsBootstrap(false);
        }
      })
      .finally(() => {
        if (active) {
          setCheckingBootstrap(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFieldErrors({});
    setSubmitting(true);
    try {
      if (needsBootstrap) {
        await bootstrap({
          username: username.trim(),
          email: email.trim(),
          full_name: fullName.trim(),
          password,
        });
      } else {
        await login({
          username: username.trim(),
          password,
        });
      }
      navigate(fromPath, { replace: true });
    } catch (err) {
      if (err instanceof ApiError) {
        setFieldErrors(err.fieldErrors);
        setError(err.message);
      } else {
        setError(err instanceof Error ? err.message : "Authentication failed.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4 py-10">
      <div className="w-full max-w-md space-y-4">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-[#1e3a5f] text-white shadow-sm">
            <GraduationCap className="h-6 w-6" />
          </div>
          <h1 className="mt-3 text-2xl font-bold tracking-tight text-slate-900">ExamSeat</h1>
          <p className="text-sm text-slate-600">University Examination Seating Management System</p>
        </div>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <CardTitle className="text-lg">
                {needsBootstrap ? "Initial Super Admin Setup" : "Examination Office Sign In"}
              </CardTitle>
              <Badge variant={needsBootstrap ? "warning" : "secondary"}>
                {checkingBootstrap ? "Checking..." : needsBootstrap ? "First Run" : "RBAC Secured"}
              </Badge>
            </div>
            <CardDescription>
              {needsBootstrap
                ? "No users exist yet. Create the initial SUPER_ADMIN account to initialize ExamSeat."
                : "Sign in with your university ExamSeat username and password."}
            </CardDescription>
          </CardHeader>

          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              {error ? (
                <div
                  role="alert"
                  className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800"
                >
                  {error}
                </div>
              ) : null}

              <div className="space-y-1">
                <label htmlFor="auth-username" className="text-xs font-medium text-slate-700">
                  Username
                </label>
                <input
                  id="auth-username"
                  type="text"
                  required
                  minLength={needsBootstrap ? 3 : 1}
                  autoComplete="username"
                  value={username}
                  onChange={(e) => {
                    setUsername(e.target.value);
                    clearFieldError("username");
                  }}
                  placeholder="controller_office"
                  className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                />
                {fieldErrors.username ? (
                  <p className="text-[11px] font-medium text-rose-700">{fieldErrors.username}</p>
                ) : needsBootstrap ? (
                  <p className="text-[11px] text-slate-500">At least 3 characters, no spaces.</p>
                ) : null}
              </div>

              {needsBootstrap ? (
                <>
                  <div className="space-y-1">
                    <label htmlFor="auth-fullname" className="text-xs font-medium text-slate-700">
                      Full Name
                    </label>
                    <input
                      id="auth-fullname"
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => {
                        setFullName(e.target.value);
                        clearFieldError("full_name");
                      }}
                      placeholder="Controller of Examinations"
                      className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                    />
                    {fieldErrors.full_name ? (
                      <p className="text-[11px] font-medium text-rose-700">{fieldErrors.full_name}</p>
                    ) : null}
                  </div>
                  <div className="space-y-1">
                    <label htmlFor="auth-email" className="text-xs font-medium text-slate-700">
                      Official Email
                    </label>
                    <input
                      id="auth-email"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => {
                        setEmail(e.target.value);
                        clearFieldError("email");
                      }}
                      placeholder="coe@university.edu"
                      className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                    />
                    {fieldErrors.email ? (
                      <p className="text-[11px] font-medium text-rose-700">{fieldErrors.email}</p>
                    ) : null}
                  </div>
                </>
              ) : null}

              <div className="space-y-1">
                <label htmlFor="auth-password" className="text-xs font-medium text-slate-700">
                  Password
                </label>
                <div className="relative">
                  <input
                    id="auth-password"
                    type={showPassword ? "text" : "password"}
                    required
                    minLength={needsBootstrap ? 8 : 1}
                    autoComplete={needsBootstrap ? "new-password" : "current-password"}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      clearFieldError("password");
                    }}
                    placeholder={needsBootstrap ? "At least 8 chars (letters + numbers)" : "Enter your password"}
                    className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 pr-10 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-slate-700"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
                {fieldErrors.password ? (
                  <p className="text-[11px] font-medium text-rose-700">{fieldErrors.password}</p>
                ) : needsBootstrap ? (
                  <p className="text-[11px] text-slate-500">
                    Minimum 8 characters, including at least one letter and one number.
                  </p>
                ) : null}
              </div>

              <Button type="submit" disabled={submitting || checkingBootstrap} className="w-full">
                {needsBootstrap ? (
                  <>
                    <UserPlus className="mr-2 h-4 w-4" />
                    {submitting ? "Creating Admin..." : "Create Super Admin & Enter"}
                  </>
                ) : (
                  <>
                    <Lock className="mr-2 h-4 w-4" />
                    {submitting ? "Signing In..." : "Sign In"}
                  </>
                )}
              </Button>
            </form>

            <div className="mt-4 flex items-start gap-2 rounded-md border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[#1e3a5f]" />
              <span>
                All allocations, manual overrides, approvals, publications, and official report downloads are recorded in the system audit trail.
              </span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
