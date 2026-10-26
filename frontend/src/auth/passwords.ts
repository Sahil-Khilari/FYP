/** The password rule the server enforces (backend/renalsense/schemas.py); undefined when it is met. */
export function passwordProblem(password: string): string | undefined {
  if (password.length < 8) return "Use at least 8 characters.";
  if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) return "Use at least one letter and one number.";
  return undefined;
}
