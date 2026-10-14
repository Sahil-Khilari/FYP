import { useState } from "react";
import { Link } from "react-router-dom";
import { UserPlus } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { paths } from "../../routes/paths";

export function SignupPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  return (
    <div className="rise-in">
      <h1 className="font-display text-2xl font-semibold text-ink-900">Create your account</h1>
      <p className="mt-1.5 text-sm text-ink-500">Start tracking your kidney health with AI-assisted assessments.</p>

      <div className="mt-6 space-y-4">
        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="fullName">
            Full name
          </label>
          <TextInput id="fullName" autoComplete="name" placeholder="Jordan Avery" value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="email">
            Email / phone
          </label>
          <TextInput id="email" type="email" autoComplete="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="dateOfBirth">
            Date of birth
          </label>
          <TextInput id="dateOfBirth" type="date" value={dateOfBirth} onChange={(e) => setDateOfBirth(e.target.value)} />
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="password">
            Password
          </label>
          <TextInput
            id="password"
            type="password"
            autoComplete="new-password"
            placeholder="At least 8 characters"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <p className="mt-1.5 text-xs text-ink-400">Use 8+ characters with a mix of upper/lowercase letters and numbers.</p>
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="confirmPassword">
            Confirm password
          </label>
          <TextInput
            id="confirmPassword"
            type="password"
            autoComplete="new-password"
            placeholder="Re-enter your password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
          />
        </div>

        <Link to={paths.dashboard}>
          <Button type="button" fullWidth icon={<UserPlus className="h-4 w-4" />}>
            Create Account
          </Button>
        </Link>
      </div>

      <p className="mt-6 text-center text-sm text-ink-500">
        Already have an account?{" "}
        <Link to={paths.login} className="font-medium text-forest-600 hover:text-forest-700">
          Log in
        </Link>
      </p>
    </div>
  );
}
