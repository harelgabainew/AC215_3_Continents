module.exports = {
  content: {
    relative: true,
    files: ['../app/page.tsx', 'content.html', '../public/landing/landing.js'],
  },
  theme: {
    extend: {
      fontFamily: {
        serif: ['"Cormorant Garamond"', 'Georgia', 'serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        alabaster: '#FAF8F5',
        parchment: '#F2EDE4',
        hairline: '#E2DDD3',
        ink: '#1B1A18',
        stone: '#59554E',
        bronze: '#8C6D32',
        bronzeLight: '#F4EFE4',
        sage: '#2D5A43',
        sageBg: '#EBF2EE',
        terracotta: '#9E473B',
        terracottaBg: '#F6ECEA',
      },
    },
  },
};
