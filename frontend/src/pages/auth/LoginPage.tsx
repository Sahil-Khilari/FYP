import { useState } from "react";
import { Link } from "react-router-dom";
import { Eye, EyeOff, LogIn } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { TextInput } from "../../components/ui/FormField";
import { paths } from "../../routes/paths";

export function LoginPage() {
  const [email, setEmail] = useState("jordan.avery@example.com");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  return (
    <div className="rise-in">
      <h1 className="font-display text-2xl font-semibold text-ink-900">Welcome back</h1>
      <p className="mt-1.5 text-sm text-ink-500">Log in to view your kidney health assessments.</p>

      <div className="mt-6 space-y-4">
        <div>
          <label className="mb-1.5 block text-sm font-medium text-ink-700" htmlFor="email">
            Email or phone
          </label>
          <TextInput
            id="email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <label className="text-sm font-medium text-ink-700" htmlFor="password">
              Password
            </label>
            <Link to={paths.forgotPassword} className="text-xs font-medium text-forest-600 hover:text-forest-700">
              Forgot password?
            </Link>
          </div>
          <div className="relative">
            <TextInput
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="pr-10"
            />
            <button
              type="button"
              className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-400 hover:text-ink-600"
              onClick={() => setShowPassword((v) => !v)}
              tabIndex={-1}
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
        </div>

        <Link to={paths.dashboard}>
          <Button type="button" fullWidth icon={<LogIn className="h-4 w-4" />}>
            Log In
          </Button>
        </Link>
      </div>

      <p className="mt-6 text-center text-sm text-ink-500">
        Don&apos;t have an account?{" "}
        <Link to={paths.signup} className="font-medium text-forest-600 hover:text-forest-700">
          Create account
        </Link>
      </p>
    </div>
  );
}
