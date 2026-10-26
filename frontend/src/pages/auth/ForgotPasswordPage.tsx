import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Mail } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { Alert } from "../../components/ui/Feedback";
import { api, errorMessage } from "../../api/client";
import { paths } from "../../routes/paths";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }
    setBusy(true);
    try {
      await api("/auth/forgot-password", { body: { email: email.trim() } });
      setSent(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rise-in">
      <h1 className="font-display text-2xl font-semibold text-ink-900">Reset your password</h1>
      <p className="mt-1.5 text-sm text-ink-500">Enter the email of your account and we&apos;ll create a password reset link.</p>

      {sent ? (
        <div className="mt-6 space-y-3">
          <Alert tone="info" title="Reset link created">
            If an account exists for {email.trim()}, a reset link valid for 30 minutes has been created.
          </Alert>
          <p className="text-xs leading-relaxed text-ink-500">
            This installation has no email service, so the link is printed in the window where the RenalSense server is
            running. Open it in this browser to choose a new password.
          </p>
        </div>
      ) : (
        <form className="mt-6 space-y-4" onSubmit={submit} noValidate>
          {error && <Alert>{error}</Alert>}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="email">
              Email
            </label>
            <TextInput id="email" type="email" autoComplete="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <Button type="submit" fullWidth icon={<Mail className="h-4 w-4" />} loading={busy} disabled={busy}>
            Create reset link
          </Button>
        </form>
      )}

      <p className="mt-6 text-center text-sm text-ink-500">
        <Link to={paths.login} className="font-medium text-forest-600 hover:text-forest-700">
          Back to login
        </Link>
      </p>
    </div>
  );
}
