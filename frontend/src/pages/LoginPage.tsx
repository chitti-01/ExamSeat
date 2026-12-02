import { useEffect, useState } from "react";
import { GraduationCap, Lock, ShieldCheck, UserPlus } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/context/AuthContext";
import { fetchBootstrapStatus } from "@/services/authService";

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, login, bootstrap } = useAuth();

  const [needsBootstrap, setNeedsBootstrap] = useState(false);
  const [checkingBootstrap, setCheckingBootstrap] = useState(true);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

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
      setError(err instanceof Error ? err.message : "Authentication failed.");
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
                  autoComplete="username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="controller_office"
                  className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                />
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
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Controller of Examinations"
                      className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                    />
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
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="coe@university.edu"
                      className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                    />
                  </div>
                </>
              ) : null}

              <div className="space-y-1">
                <label htmlFor="auth-password" className="text-xs font-medium text-slate-700">
                  Password
                </label>
                <input
                  id="auth-password"
                  type="password"
                  required
                  minLength={8}
                  autoComplete={needsBootstrap ? "new-password" : "current-password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1e3a5f] focus:outline-none"
                />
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
