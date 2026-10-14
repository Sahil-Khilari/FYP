import { useState } from "react";
import { Link } from "react-router-dom";
import { Mail } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { paths } from "../../routes/paths";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");

  return (
    <div className="rise-in">
      <h1 className="font-display text-2xl font-semibold text-ink-900">Reset your password</h1>
      <p className="mt-1.5 text-sm text-ink-500">Enter the email associated with your account and we&apos;ll send reset instructions.</p>

      <div className="mt-6 space-y-4">
        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="email">
            Email
          </label>
          <TextInput id="email" type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <Button type="button" fullWidth icon={<Mail className="h-4 w-4" />}>
          Send reset instructions
        </Button>
      </div>

      <p className="mt-6 text-center text-sm text-ink-500">
        <Link to={paths.login} className="font-medium text-forest-600 hover:text-forest-700">
          Back to login
        </Link>
      </p>
    </div>
  );
}
