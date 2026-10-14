import { useSyncExternalStore } from "react";
import { getTheme, setTheme, subscribeToThemeChange, toggleTheme, type Theme } from "../utils/theme";

export function useDarkMode(): { theme: Theme; isDark: boolean; toggle: () => void; setTheme: (t: Theme) => void } {
  const theme = useSyncExternalStore(subscribeToThemeChange, getTheme);
  return { theme, isDark: theme === "dark", toggle: toggleTheme, setTheme };
}
