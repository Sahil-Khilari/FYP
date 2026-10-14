import { useState } from "react";
import { CalendarDays, Mail, Save } from "lucide-react";
import { Card, CardHeader } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { TextInput, Select } from "../../components/ui/FormField";
import { SAMPLE_PATIENT } from "../../data/sampleContent";
import { formatDate } from "../../utils/format";
import type { Gender } from "../../types";

export function ProfilePage() {
  const [name, setName] = useState(SAMPLE_PATIENT.name);
  const [gender, setGender] = useState<Gender>(SAMPLE_PATIENT.gender);
  const [dateOfBirth, setDateOfBirth] = useState(SAMPLE_PATIENT.date_of_birth);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="rise-in">
        <p className="text-xs font-semibold uppercase tracking-wide text-forest-600">Profile</p>
        <h1 className="font-display mt-1 text-2xl font-semibold text-ink-900">Patient Profile</h1>
        <p className="mt-1 text-sm text-ink-500">
          This information is separate from your assessment history — changing it won&apos;t modify past results.
        </p>
      </div>

      <Card className="rise-in">
        <div className="mb-5 flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-forest-100 text-lg font-bold text-forest-700">
            {name.slice(0, 1).toUpperCase()}
          </div>
          <div>
            <p className="font-display text-base font-semibold text-ink-900">{name}</p>
            <p className="flex items-center gap-1.5 text-sm text-ink-500">
              <Mail className="h-3.5 w-3.5" /> {SAMPLE_PATIENT.email}
            </p>
            <p className="mt-0.5 flex items-center gap-1.5 text-xs text-ink-400">
              <CalendarDays className="h-3 w-3" /> Account created {formatDate(SAMPLE_PATIENT.created_at)}
            </p>
          </div>
        </div>

        <div className="space-y-4 border-t border-ink-100 pt-5">
          <CardHeader title="Edit Profile Information" />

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
                Gender
              </label>
              <Select id="gender" value={gender} onChange={(e) => setGender(e.target.value as Gender)}>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
                <option value="prefer_not_to_say">Prefer not to say</option>
              </Select>
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-medium text-ink-700">Email</label>
            <TextInput value={SAMPLE_PATIENT.email} disabled className="cursor-not-allowed bg-ink-50 text-ink-400" />
            <p className="mt-1.5 text-xs text-ink-400">Contact support to change the email associated with your account.</p>
          </div>

          <Button type="button" icon={<Save className="h-4 w-4" />}>
            Save Changes
          </Button>
        </div>
      </Card>
    </div>
  );
}
