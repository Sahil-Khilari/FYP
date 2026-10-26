import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Database, FileX2, KeyRound, LogOut, Monitor, Moon, ShieldCheck, Trash2 } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { Alert } from "../../components/ui/Feedback";
import { Modal } from "../../components/ui/Modal";
import { setUser, signOut, useUser } from "../../auth/session";
import { passwordProblem } from "../../auth/passwords";
import { api, errorMessage } from "../../api/client";
import { paths } from "../../routes/paths";
import { useDarkMode } from "../../hooks/useDarkMode";

export function SettingsPage() {
  const user = useUser();
  const navigate = useNavigate();
  const { isDark, toggle: toggleDarkMode } = useDarkMode();

  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [pwMessage, setPwMessage] = useState<{ tone: "info" | "error"; text: string } | null>(null);
  const [pwBusy, setPwBusy] = useState(false);

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);

  async function changePassword(e: FormEvent) {
    e.preventDefault();
    setPwMessage(null);
    const weak = passwordProblem(next);
    if (!current) return setPwMessage({ tone: "error", text: "Enter your current password." });
    if (weak) return setPwMessage({ tone: "error", text: `New password: ${weak}` });
    if (next !== confirm) return setPwMessage({ tone: "error", text: "The new passwords do not match." });
    setPwBusy(true);
    try {
      const r = await api<{ detail: string }>("/me/password", { body: { current_password: current, new_password: next } });
      setPwMessage({ tone: "info", text: r.detail });
      setCurrent("");
      setNext("");
      setConfirm("");
    } catch (err) {
      setPwMessage({ tone: "error", text: errorMessage(err) });
    } finally {
      setPwBusy(false);
    }
  }

  async function deleteAccount() {
    setDeleteError(null);
    setDeleteBusy(true);
    try {
      await api("/me/delete", { body: { password: deletePassword } });
      setUser(null);
      navigate(paths.landing, { replace: true });
    } catch (err) {
      setDeleteError(errorMessage(err));
      setDeleteBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Settings</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Settings &amp; Privacy</h1>
      </div>

      <Card className="rise-in">
        <CardHeader title="Change Password" subtitle="Other browsers signed in to your account are signed out." />
        <form className="space-y-4" onSubmit={changePassword} noValidate>
          {pwMessage && <Alert tone={pwMessage.tone}>{pwMessage.text}</Alert>}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="currentPassword">
              Current password
            </label>
            <TextInput id="currentPassword" type="password" autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="newPassword">
                New password
              </label>
              <TextInput id="newPassword" type="password" autoComplete="new-password" value={next} onChange={(e) => setNext(e.target.value)} />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="confirmNewPassword">
                Confirm new password
              </label>
              <TextInput id="confirmNewPassword" type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} />
            </div>
          </div>
          <Button type="submit" icon={<KeyRound className="h-4 w-4" />} loading={pwBusy} disabled={pwBusy}>
            Update Password
          </Button>
        </form>

        <div className="mt-5 flex items-center justify-between gap-3 rounded-lg bg-ink-50 px-4 py-3">
          <div className="flex min-w-0 items-center gap-2.5 text-sm text-ink-600">
            <Monitor className="h-4 w-4 shrink-0 text-ink-400" />
            <div className="min-w-0">
              <p className="font-medium text-ink-700">Current session</p>
              <p className="truncate text-xs text-ink-400">Signed in as {user.email}</p>
            </div>
          </div>
          <Button
            variant="ghost"
            size="sm"
            icon={<LogOut className="h-4 w-4" />}
            onClick={async () => {
              await signOut();
              navigate(paths.login, { replace: true });
            }}
          >
            Logout
          </Button>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader title="Privacy" subtitle="How your medical data is stored and used." />
        <div className="space-y-3 text-sm leading-relaxed text-ink-600">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
            <p>Your assessments are stored in the RenalSense database, linked to your account only; no other user can open them.</p>
          </div>
          <div className="flex items-start gap-2.5">
            <Database className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
            <p>Your password is stored only as a scrypt hash, and your sign-in session in an HTTP-only cookie that page scripts cannot read.</p>
          </div>
          <div className="flex items-start gap-2.5">
            <FileX2 className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
            <p>Uploaded reports are read once to find your test results and are not stored; only the values you confirm are saved.</p>
          </div>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader title="Preferences" />
        <ToggleRow icon={Moon} label="Dark mode" description="Deep green background with cream text, easier on the eyes at night." checked={isDark} onChange={toggleDarkMode} />
      </Card>

      <Card className="rise-in border-[#e3b8ac]">
        <CardHeader title="Delete Account" subtitle="Permanently remove your account and all of your assessments." />
        <Button variant="danger" icon={<Trash2 className="h-4 w-4" />} onClick={() => setDeleteOpen(true)}>
          Delete Account
        </Button>
      </Card>

      <Modal open={deleteOpen} onClose={() => setDeleteOpen(false)}>
        <h2 className="font-display text-lg font-semibold text-ink-900">Delete your account?</h2>
        <p className="mt-1.5 text-sm text-ink-500">
          This permanently deletes your account and all assessment history from the database. It cannot be undone.
        </p>
        <div className="mt-4">
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="deletePassword">
            Enter your password to confirm
          </label>
          <TextInput id="deletePassword" type="password" autoComplete="current-password" value={deletePassword} onChange={(e) => setDeletePassword(e.target.value)} />
          {deleteError && <p className="mt-1.5 text-xs font-medium text-clay-700">{deleteError}</p>}
        </div>
        <div className="mt-5 flex gap-3">
          <Button variant="outline" fullWidth onClick={() => setDeleteOpen(false)}>
            Cancel
          </Button>
          <Button variant="danger" fullWidth onClick={() => void deleteAccount()} loading={deleteBusy} disabled={deleteBusy || !deletePassword}>
            Delete Account
          </Button>
        </div>
      </Modal>
    </div>
  );
}

function ToggleRow({
  icon: Icon,
  label,
  description,
  checked,
  onChange,
}: {
  icon: typeof Moon;
  label: string;
  description: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div className="flex items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0 text-ink-400" />
        <div>
          <p className="text-sm font-medium text-ink-700">{label}</p>
          <p className="text-xs text-ink-400">{description}</p>
        </div>
      </div>
      <button
        role="switch"
        aria-checked={checked}
        aria-label={label}
        onClick={() => onChange(!checked)}
        className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${checked ? "bg-forest-600" : "bg-ink-200"}`}
      >
        <span className={`absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${checked ? "translate-x-5" : "translate-x-0"}`} />
      </button>
    </div>
  );
}
