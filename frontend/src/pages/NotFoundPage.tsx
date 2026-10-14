import { Link } from "react-router-dom";
import { Button } from "../components/ui/Button";
import { paths } from "../routes/paths";

export function NotFoundPage() {
  return (
    <div className="rise-in flex min-h-screen flex-col items-center justify-center gap-3 bg-surface px-4 text-center">
      <p className="font-display text-sm font-semibold text-forest-600">404</p>
      <h1 className="font-display text-2xl font-semibold text-ink-900">Page not found</h1>
      <p className="max-w-sm text-sm text-ink-500">The page you're looking for doesn't exist or may have moved.</p>
      <Link to={paths.dashboard}>
        <Button className="mt-2">Back to Dashboard</Button>
      </Link>
    </div>
  );
}
