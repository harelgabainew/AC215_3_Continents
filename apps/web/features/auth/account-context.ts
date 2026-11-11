'use client';

import { createContext } from 'react';

export interface Account {
  email: string;
  signOut: () => void;
}

/** Null when no sign-in gate is configured or nobody is signed in. */
export const AccountContext = createContext<Account | null>(null);
