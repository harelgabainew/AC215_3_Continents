import Script from 'next/script';

import landing from '@/landing/content.html?raw';
import '@/landing/fonts.css';
import '@/landing/landing.css';

export default function LandingPage() {
  return (
    <>
      <div
        className="selection:bg-bronze/15 selection:text-bronze overflow-x-clip"
        dangerouslySetInnerHTML={{ __html: landing }}
      />
      <Script
        src="/landing/landing.js"
        type="module"
        strategy="afterInteractive"
      />
    </>
  );
}
