import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'The Antagonist',
  description:
    'Check economic claims against trusted public data and inspect the evidence behind each result.',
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
