'use client';

import { Button } from '@/components/ui/button';
import { useContext, type ReactNode } from 'react';

import { AccountContext } from './account-context';

/**
 * Places the signed-in account beside existing header content. Without a
 * signed-in account it renders that content unchanged.
 */
export default function AccountControl({ children }: { children: ReactNode }) {
  const account = useContext(AccountContext);
  if (!account) return children;
  return (
    <div className="flex min-w-0 items-center gap-4">
      {children}
      <div className="flex min-w-0 items-center gap-1 text-[0.8rem] text-muted-foreground">
        <span className="max-w-56 truncate max-sm:hidden" title={account.email}>
          {account.email}
        </span>
        <Button
          variant="ghost"
          size="xs"
          className="text-[0.8rem] font-normal text-muted-foreground"
          title={`Signed in as ${account.email}`}
          onClick={account.signOut}
        >
          Sign out
        </Button>
      </div>
    </div>
  );
}
