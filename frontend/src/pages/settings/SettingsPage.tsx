import { useState } from "react";
import { Link } from "react-router-dom";
import { Bell, Database, KeyRound, LogOut, Monitor, Moon, ShieldCheck, Trash2 } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { Modal } from "../../components/ui/Modal";
import { SAMPLE_PATIENT } from "../../data/sampleContent";
import { paths } from "../../routes/paths";
import { useDarkMode } from "../../hooks/useDarkMode";

export function SettingsPage() {
  const [notifyEmail, setNotifyEmail] = useState(true);
  const [notifyProduct, setNotifyProduct] = useState(false);
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const { isDark, toggle: toggleDarkMode } = useDarkMode();

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Settings</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Settings &amp; Privacy</h1>
      </div>

      <Card className="rise-in">
        <CardHeader title="Account" subtitle="Manage your password, session, and login." />
        <div className="space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="currentPassword">
              Current password
            </label>
            <TextInput id="currentPassword" type="password" />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="newPassword">
                New password
              </label>
              <TextInput id="newPassword" type="password" />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="confirmNewPassword">
                Confirm new password
              </label>
              <TextInput id="confirmNewPassword" type="password" />
            </div>
          </div>
          <Button type="button" icon={<KeyRound className="h-4 w-4" />}>
            Update Password
          </Button>
        </div>

        <div className="mt-5 flex items-center justify-between rounded-lg bg-ink-50 px-4 py-3">
          <div className="flex items-center gap-2.5 text-sm text-ink-600">
            <Monitor className="h-4 w-4 text-ink-400" />
            <div>
              <p className="font-medium text-ink-700">Current session</p>
              <p className="text-xs text-ink-400">Signed in as {SAMPLE_PATIENT.email}</p>
            </div>
          </div>
          <Link to={paths.landing}>
            <Button variant="ghost" size="sm" icon={<LogOut className="h-4 w-4" />}>
              Logout
            </Button>
          </Link>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader title="Privacy" subtitle="How your medical data is stored and used." />
        <div className="space-y-3 text-sm leading-relaxed text-ink-600">
          <div className="flex items-start gap-2.5">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
            <p>Your assessments, uploaded reports, and predictions are associated only with your authenticated account and are never visible to other patients.</p>
          </div>
          <div className="flex items-start gap-2.5">
            <Database className="mt-0.5 h-4 w-4 shrink-0 text-forest-600" />
            <p>Uploaded reports are used only to extract clinical values for your review; the input source (manual or OCR) is stored alongside each assessment for transparency.</p>
          </div>
        </div>
      </Card>

      <Card className="rise-in">
        <CardHeader title="Preferences" />
        <div className="space-y-4">
          <ToggleRow icon={Moon} label="Dark mode" description="Deep green background with cream text, easier on the eyes at night." checked={isDark} onChange={toggleDarkMode} />
          <ToggleRow icon={Bell} label="Email notifications" description="Receive an email when a new assessment finishes processing." checked={notifyEmail} onChange={setNotifyEmail} />
          <ToggleRow icon={Bell} label="Product updates" description="Occasional emails about new features and improvements." checked={notifyProduct} onChange={setNotifyProduct} />
        </div>
      </Card>

      <Card className="rise-in border-[#e3b8ac]">
        <CardHeader title="Delete Account" subtitle="Permanently remove your account and all associated assessment data." />
        <Button variant="danger" icon={<Trash2 className="h-4 w-4" />} onClick={() => setDeleteModalOpen(true)}>
          Delete Account
        </Button>
      </Card>

      <Modal open={deleteModalOpen} onClose={() => setDeleteModalOpen(false)}>
        <h2 className="font-display text-lg font-semibold text-ink-900">Delete your account?</h2>
        <p className="mt-1.5 text-sm text-ink-500">
          This will permanently delete your account and all assessment history. This action cannot be undone.
        </p>
        <div className="mt-5 flex gap-3">
          <Button variant="outline" fullWidth onClick={() => setDeleteModalOpen(false)}>
            Cancel
          </Button>
          <Button variant="danger" fullWidth onClick={() => setDeleteModalOpen(false)}>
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
  icon: typeof Bell;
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
        onClick={() => onChange(!checked)}
        className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${checked ? "bg-forest-600" : "bg-ink-200"}`}
      >
        <span className={`absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow transition-transform ${checked ? "translate-x-5" : "translate-x-0"}`} />
      </button>
    </div>
  );
}
