import type { Metadata } from 'next';
import '../globals.css';
import '../findings.css';

export const metadata: Metadata = {
  title: 'Antagonist | Analysis workspace',
  description:
    'Inspect claims, shared evidence, opposing cases, and transparent synthesis.',
};

export default function AnalysisLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return children;
}
