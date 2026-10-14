import type { ReactNode } from "react";
import { createPortal } from "react-dom";

export function Modal({
  open,
  onClose,
  children,
  dismissible = true,
}: {
  open: boolean;
  onClose?: () => void;
  children: ReactNode;
  dismissible?: boolean;
}) {
  if (!open) return null;

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink-900/50 px-4">
      <div className="absolute inset-0" onClick={dismissible ? onClose : undefined} aria-hidden="true" />
      <div className="soft-pop relative w-full max-w-md rounded-xl bg-surface-raised p-6 shadow-xl">{children}</div>
    </div>,
    document.body,
  );
}
