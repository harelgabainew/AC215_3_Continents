import type { Metadata } from 'next';
import './globals.css';
import './findings.css';

export const metadata: Metadata = {
  title: 'Antagonist — Every side of the evidence',
  description:
    'Inspect claims, shared evidence, opposing cases, and transparent synthesis.',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
