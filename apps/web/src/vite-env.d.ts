/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "true" enables labeled synthetic fixture responses (development only). Anything else means real API only. */
  readonly VITE_ENABLE_FIXTURES?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
