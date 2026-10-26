import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { UserPlus } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { Select, TextInput } from "../../components/ui/FormField";
import { Alert } from "../../components/ui/Feedback";
import { signUp } from "../../auth/session";
import { passwordProblem } from "../../auth/passwords";
import { ApiError, errorMessage } from "../../api/client";
import { paths } from "../../routes/paths";
import type { Gender } from "../../types";

type Errors = Partial<Record<"name" | "email" | "date_of_birth" | "gender" | "password" | "confirm", string>>;

export function SignupPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [gender, setGender] = useState<Gender | "">("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [errors, setErrors] = useState<Errors>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const found: Errors = {};
    if (!name.trim()) found.name = "Enter your name.";
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())) found.email = "Enter a valid email address.";
    if (dateOfBirth && new Date(dateOfBirth) > new Date()) found.date_of_birth = "Enter a valid date of birth.";
    const weak = passwordProblem(password);
    if (weak) found.password = weak;
    if (confirmPassword !== password) found.confirm = "The passwords do not match.";
    setErrors(found);
    if (Object.keys(found).length) return;

    setBusy(true);
    try {
      await signUp({ name: name.trim(), email: email.trim(), password, date_of_birth: dateOfBirth || null, gender: gender || null });
      navigate(paths.dashboard, { replace: true });
    } catch (err) {
      if (err instanceof ApiError && Object.keys(err.fields).length) setErrors(err.fields as Errors);
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  const field = (id: keyof Errors, label: string, input: React.ReactNode, hint?: string) => (
    <div>
      <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor={id}>
        {label}
      </label>
      {input}
      {errors[id] ? <p className="mt-1.5 text-xs font-medium text-clay-700">{errors[id]}</p> : hint && <p className="mt-1.5 text-xs text-ink-400">{hint}</p>}
    </div>
  );

  return (
    <div className="rise-in">
      <h1 className="font-display text-2xl font-semibold text-ink-900">Create your account</h1>
      <p className="mt-1.5 text-sm text-ink-500">Start tracking your kidney health with AI-assisted assessments.</p>

      <form className="mt-6 space-y-4" onSubmit={submit} noValidate>
        {error && <Alert title="Could not create the account">{error}</Alert>}
        {field("name", "Full name", <TextInput id="name" autoComplete="name" value={name} invalid={!!errors.name} onChange={(e) => setName(e.target.value)} />)}
        {field("email", "Email", <TextInput id="email" type="email" autoComplete="email" placeholder="you@example.com" value={email} invalid={!!errors.email} onChange={(e) => setEmail(e.target.value)} />)}
        <div className="grid gap-4 sm:grid-cols-2">
          {field("date_of_birth", "Date of birth", <TextInput id="date_of_birth" type="date" value={dateOfBirth} invalid={!!errors.date_of_birth} onChange={(e) => setDateOfBirth(e.target.value)} />)}
          {field(
            "gender",
            "Sex",
            <Select id="gender" value={gender} onChange={(e) => setGender(e.target.value as Gender | "")}>
              <option value="">Select…</option>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
              <option value="prefer_not_to_say">Prefer not to say</option>
            </Select>,
          )}
        </div>
        <p className="-mt-2 text-xs text-ink-400">Optional. Used to fill in age and sex on new assessments; you can change them each time.</p>
        {field(
          "password",
          "Password",
          <TextInput id="password" type="password" autoComplete="new-password" placeholder="At least 8 characters" value={password} invalid={!!errors.password} onChange={(e) => setPassword(e.target.value)} />,
          "At least 8 characters, with letters and numbers.",
        )}
        {field(
          "confirm",
          "Confirm password",
          <TextInput id="confirm" type="password" autoComplete="new-password" placeholder="Re-enter your password" value={confirmPassword} invalid={!!errors.confirm} onChange={(e) => setConfirmPassword(e.target.value)} />,
        )}

        <Button type="submit" fullWidth icon={<UserPlus className="h-4 w-4" />} loading={busy} disabled={busy}>
          Create Account
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-ink-500">
        Already have an account?{" "}
        <Link to={paths.login} className="font-medium text-forest-600 hover:text-forest-700">
          Log in
        </Link>
      </p>
    </div>
  );
}
