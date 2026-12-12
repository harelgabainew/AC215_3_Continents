'use client';

import { SESSION_EXPIRED_MESSAGE } from '@/api/client';
import {
  loadRuntimeConfig,
  RuntimeConfigError,
  type FirebaseWebConfig,
} from '@/api/runtime-config';
import {
  configureApiSession,
  onSessionExpired,
  resetApiSession,
} from '@/api/session';
import type { Auth } from 'firebase/auth';
import { AlertCircle } from 'lucide-react';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import WorkspaceBrand from '@/features/workspace/WorkspaceBrand';

import { AccountContext } from './account-context';
import { authErrorCode, describeSignInError } from './sign-in-errors';

type GateState =
  | { status: 'loading' }
  | { status: 'open' }
  | { status: 'error'; message: string }
  | { status: 'signed-out' }
  | { status: 'signed-in'; email: string };

interface FirebaseSession {
  auth: Auth;
  sdk: typeof import('firebase/auth');
}

/** Firebase loads only when the deployed configuration enables sign-in. */
async function startFirebase(
  config: FirebaseWebConfig,
): Promise<FirebaseSession> {
  const [app, sdk] = await Promise.all([
    import('firebase/app'),
    import('firebase/auth'),
  ]);
  const firebaseApp = app.getApps()[0] ?? app.initializeApp(config);
  return { auth: sdk.getAuth(firebaseApp), sdk };
}

function GateShell({ children }: { children: ReactNode }) {
  return (
    <div className="app-shell">
      <header className="topbar">
        <WorkspaceBrand />
      </header>
      <main className="workspace step-0">{children}</main>
    </div>
  );
}

/**
 * Loads `/app-config.json`, configures the API session and, when Firebase is
 * configured, requires Google sign-in before rendering the workspace.
 */
export default function AuthGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<GateState>({ status: 'loading' });
  const [busy, setBusy] = useState(false);
  const [signInError, setSignInError] = useState('');
  const [notice, setNotice] = useState('');
  const [offline, setOffline] = useState(false);
  const session = useRef<FirebaseSession | null>(null);

  useEffect(() => {
    let cancelled = false;
    let stop = () => {};
    async function start() {
      let config;
      try {
        config = await loadRuntimeConfig();
      } catch (error) {
        if (!cancelled)
          setState({
            status: 'error',
            message: `The site configuration (app-config.json) is invalid or unavailable. ${
              error instanceof RuntimeConfigError
                ? error.message
                : 'It could not be loaded.'
            }`,
          });
        return;
      }
      if (cancelled) return;
      if (!config.firebase) {
        configureApiSession({
          apiBaseUrl: config.apiBaseUrl,
          getToken: null,
          offline: config.offline === true,
        });
        setOffline(config.offline === true);
        setState({ status: 'open' });
        return;
      }
      let firebase: FirebaseSession;
      try {
        firebase = await startFirebase(config.firebase);
      } catch {
        if (!cancelled)
          setState({
            status: 'error',
            message:
              'Google sign-in could not be started with the site configuration. Reload to retry.',
          });
        return;
      }
      if (cancelled) return;
      const { auth, sdk } = firebase;
      session.current = firebase;
      configureApiSession({
        apiBaseUrl: config.apiBaseUrl,
        // Firebase refreshes an expired ID token before returning it.
        getToken: async () => (await auth.currentUser?.getIdToken()) ?? null,
      });
      // Completes a redirect sign-in started after a blocked popup.
      sdk.getRedirectResult(auth).catch((error: unknown) => {
        if (!cancelled) setSignInError(describeSignInError(error));
      });
      const stopAuth = sdk.onAuthStateChanged(auth, (user) => {
        if (cancelled) return;
        configureApiSession({ accountId: user?.uid ?? null });
        setState(
          user
            ? { status: 'signed-in', email: user.email ?? 'Signed in' }
            : { status: 'signed-out' },
        );
        if (user) {
          setSignInError('');
          setNotice('');
        }
      });
      const stopExpired = onSessionExpired(() => {
        setNotice(SESSION_EXPIRED_MESSAGE);
        void sdk.signOut(auth);
      });
      stop = () => {
        stopAuth();
        stopExpired();
      };
    }
    void start();
    return () => {
      cancelled = true;
      stop();
      session.current = null;
      resetApiSession();
    };
  }, []);

  async function signIn() {
    const firebase = session.current;
    if (!firebase || busy) return;
    const { auth, sdk } = firebase;
    const provider = new sdk.GoogleAuthProvider();
    // Lets someone switch accounts after signing out of a disallowed one.
    provider.setCustomParameters({ prompt: 'select_account' });
    setBusy(true);
    setSignInError('');
    setNotice('');
    try {
      await sdk.signInWithPopup(auth, provider);
    } catch (error) {
      if (authErrorCode(error) === 'auth/popup-blocked') {
        try {
          await sdk.signInWithRedirect(auth, provider);
          return;
        } catch (redirectError) {
          setSignInError(describeSignInError(redirectError));
        }
      } else {
        setSignInError(describeSignInError(error));
      }
    } finally {
      setBusy(false);
    }
  }

  function signOut() {
    const firebase = session.current;
    if (!firebase) return;
    setNotice('');
    void firebase.sdk.signOut(firebase.auth);
  }

  // Render nothing while the configuration loads, so no API request can start
  // before the session knows its origin and token provider.
  if (state.status === 'loading') return null;
  if (state.status === 'open')
    return (
      <>
        {offline && (
          <output className="notice block">
            Offline demonstration — load an example to explore cached evidence
            and reports. No live sources or new model inference. Edited inputs
            may be unavailable.
          </output>
        )}
        {children}
      </>
    );
  if (state.status === 'signed-in')
    return (
      <AccountContext.Provider value={{ email: state.email, signOut }}>
        {children}
      </AccountContext.Provider>
    );
  if (state.status === 'error')
    return (
      <GateShell>
        <div className="page-heading" role="alert">
          <div>
            <p className="eyebrow">Configuration error</p>
            <h1>Antagonist could not start.</h1>
            <p>{state.message}</p>
          </div>
        </div>
        <div className="mx-auto max-w-[650px]">
          <button className="primary" onClick={() => window.location.reload()}>
            Reload
          </button>
        </div>
      </GateShell>
    );
  return (
    <GateShell>
      <div className="page-heading">
        <div>
          <p className="eyebrow">Sign in required</p>
          <p>
            Check one person’s argument against source evidence. Sign in with an
            approved Google account to continue.
          </p>
        </div>
      </div>
      <div className="mx-auto max-w-[650px]">
        <button className="primary" disabled={busy} onClick={signIn}>
          {busy ? 'Signing in…' : 'Sign in with Google'}
        </button>
        {notice && <output className="notice block">{notice}</output>}
        {signInError && (
          <div role="alert" className="notice error">
            <AlertCircle size={17} />
            {signInError}
          </div>
        )}
      </div>
    </GateShell>
  );
}
