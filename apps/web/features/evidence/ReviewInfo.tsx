'use client';

import { Popover } from '@base-ui/react/popover';
import { Info, X } from 'lucide-react';
import type { ReactNode } from 'react';

export default function ReviewInfo({
  label,
  title = label,
  iconOnly = false,
  children,
}: {
  label: string;
  title?: string;
  iconOnly?: boolean;
  children: ReactNode;
}) {
  return (
    <Popover.Root>
      <Popover.Trigger
        className="review-info-trigger"
        aria-label={iconOnly ? label : undefined}
        title={iconOnly ? label : undefined}
      >
        <Info size={14} aria-hidden="true" /> {!iconOnly && label}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Positioner
          className="review-info-positioner"
          side="bottom"
          align="end"
          sideOffset={8}
          collisionPadding={12}
        >
          <Popover.Popup className="review-info-popup">
            <Popover.Title>{title}</Popover.Title>
            <Popover.Close aria-label="Close information">
              <X size={16} aria-hidden="true" />
            </Popover.Close>
            <div className="review-info-copy">{children}</div>
          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
}
