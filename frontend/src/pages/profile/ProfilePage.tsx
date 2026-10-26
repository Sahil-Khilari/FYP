import { useState, type FormEvent } from "react";
import { CalendarDays, Mail, Save } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { TextInput, Select } from "../../components/ui/FormField";
import { Alert } from "../../components/ui/Feedback";
import { setUser, useUser } from "../../auth/session";
import { api, errorMessage } from "../../api/client";
import { displayName, formatDate } from "../../utils/format";
import type { Gender, User } from "../../types";

export function ProfilePage() {
  const user = useUser();
  const [name, setName] = useState(user.name);
  const [gender, setGender] = useState<Gender | "">(user.gender ?? "");
  const [dateOfBirth, setDateOfBirth] = useState(user.date_of_birth ?? "");
  const [message, setMessage] = useState<{ tone: "info" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function save(e: FormEvent) {
    e.preventDefault();
    setMessage(null);
    if (!name.trim()) return setMessage({ tone: "error", text: "Enter your name." });
    setBusy(true);
    try {
      const updated = await api<User>("/me", { method: "PATCH", body: { name: name.trim(), date_of_birth: dateOfBirth || null, gender: gender || null } });
      setUser(updated);
      setMessage({ tone: "info", text: "Your profile has been saved." });
    } catch (err) {
      setMessage({ tone: "error", text: errorMessage(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Profile</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Your Profile</h1>
        <p className="mt-1 text-sm text-ink-500">
          Your date of birth and sex fill in new assessments automatically. Changing them does not change past results.
        </p>
      </div>

      <Card className="rise-in">
        <div className="mb-5 flex items-center gap-4">
          <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-forest-100 text-lg font-bold text-forest-700">
            {user.name.slice(0, 1).toUpperCase()}
          </div>
          <div className="min-w-0">
            <p className="font-display truncate text-base font-semibold text-ink-900">{displayName(user.name)}</p>
            <p className="flex items-center gap-1.5 truncate text-sm text-ink-500">
              <Mail className="h-3.5 w-3.5 shrink-0" /> {user.email}
            </p>
            <p className="mt-0.5 flex items-center gap-1.5 text-xs text-ink-400">
              <CalendarDays className="h-3 w-3" /> Account created {formatDate(user.created_at)}
            </p>
          </div>
        </div>

        <form className="space-y-4 border-t border-ink-100 pt-5" onSubmit={save} noValidate>
          <CardHeader title="Edit Profile Information" />
          {message && <Alert tone={message.tone}>{message.text}</Alert>}

          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="name">
              Full Name
            </label>
            <TextInput id="name" value={name} onChange={(e) => setName(e.target.value)} />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="dob">
                Date of Birth
              </label>
              <TextInput id="dob" type="date" value={dateOfBirth} onChange={(e) => setDateOfBirth(e.target.value)} />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="gender">
                Sex
              </label>
              <Select id="gender" value={gender} onChange={(e) => setGender(e.target.value as Gender | "")}>
                <option value="">Not set</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
                <option value="prefer_not_to_say">Prefer not to say</option>
              </Select>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="email">
              Email
            </label>
            <TextInput id="email" value={user.email} disabled className="cursor-not-allowed bg-ink-50 text-ink-400" />
            <p className="mt-1.5 text-xs text-ink-400">Your email is your sign-in name and cannot be changed here.</p>
          </div>

          <Button type="submit" icon={<Save className="h-4 w-4" />} loading={busy} disabled={busy}>
            Save Changes
          </Button>
        </form>
      </Card>
    </div>
  );
}
