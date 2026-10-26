import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { KeyRound } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { Alert } from "../../components/ui/Feedback";
import { api, errorMessage } from "../../api/client";
import { setUser } from "../../auth/session";
import { paths } from "../../routes/paths";
import { passwordProblem } from "../../auth/passwords";

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const weak = passwordProblem(password);
    if (weak) return setError(weak);
    if (password !== confirm) return setError("The passwords do not match.");
    setError(null);
    setBusy(true);
    try {
      await api("/auth/reset-password", { body: { token, new_password: password } });
      setUser(null); // every session of the account was signed out
      setDone(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rise-in">
      <h1 className="font-display text-2xl font-semibold text-ink-900">Choose a new password</h1>
      {!token ? (
        <Alert title="Missing reset link">Open the full reset link, or request a new one.</Alert>
      ) : done ? (
        <div className="mt-6 space-y-4">
          <Alert tone="info" title="Password changed">You can now log in with your new password.</Alert>
          <Link to={paths.login}>
            <Button fullWidth>Go to login</Button>
          </Link>
        </div>
      ) : (
        <form className="mt-6 space-y-4" onSubmit={submit} noValidate>
          {error && <Alert>{error}</Alert>}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="password">
              New password
            </label>
            <TextInput id="password" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
            <p className="mt-1.5 text-xs text-ink-400">At least 8 characters, with letters and numbers.</p>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="confirm">
              Confirm new password
            </label>
            <TextInput id="confirm" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
          </div>
          <Button type="submit" fullWidth icon={<KeyRound className="h-4 w-4" />} loading={busy} disabled={busy}>
            Set new password
          </Button>
        </form>
      )}
      <p className="mt-6 text-center text-sm text-ink-500">
        <Link to={paths.forgotPassword} className="font-medium text-forest-600 hover:text-forest-700">
          Request a new link
        </Link>
      </p>
    </div>
  );
}
