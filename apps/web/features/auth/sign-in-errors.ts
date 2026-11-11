/** Firebase Auth error codes that need no message: the user chose to stop. */
const SILENT_CODES = new Set([
  'auth/popup-closed-by-user',
  'auth/cancelled-popup-request',
  'auth/user-cancelled',
]);

const MESSAGES: Record<string, string> = {
  'auth/unauthorized-domain':
    'This site is not authorized for Google sign-in. Ask the administrator to add this domain to Firebase Authentication.',
  'auth/operation-not-allowed':
    'Google sign-in is not enabled for this project.',
  'auth/network-request-failed':
    'Google sign-in could not be reached. Check your connection and retry.',
  'auth/user-disabled': 'This account has been disabled.',
  'auth/too-many-requests':
    'Too many sign-in attempts. Wait a moment and retry.',
  'auth/popup-blocked':
    'The sign-in window was blocked. Allow pop-ups for this site and retry.',
  'auth/invalid-api-key':
    'Sign-in is misconfigured for this site (invalid API key).',
};

export function authErrorCode(error: unknown): string {
  return typeof error === 'object' &&
    error !== null &&
    'code' in error &&
    typeof error.code === 'string'
    ? error.code
    : '';
}

/** A user-facing message, or '' when the error should stay silent. */
export function describeSignInError(error: unknown): string {
  const code = authErrorCode(error);
  if (SILENT_CODES.has(code)) return '';
  return (
    MESSAGES[code] ??
    `Google sign-in failed${code ? ` (${code})` : ''}. Please retry.`
  );
}
