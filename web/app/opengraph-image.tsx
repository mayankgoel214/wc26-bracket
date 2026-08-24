import { ImageResponse } from 'next/og';

export const size = { width: 1200, height: 630 };
export const contentType = 'image/png';
export const alt = 'WC 2026 — World Cup Bracket Challenge';

/** Generated at build time so pasting the link anywhere yields a real card. */
export default function OgImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: '100%',
          height: '100%',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          background: '#0B1E13',
          padding: 80,
        }}
      >
        <div style={{ fontSize: 28, color: '#3DDC84', letterSpacing: 4 }}>WC 2026</div>
        <div style={{ fontSize: 64, color: '#F2FBF5', marginTop: 28, lineHeight: 1.15 }}>
          World Cup Bracket Challenge
        </div>
        <div style={{ fontSize: 28, color: '#F2FBF5', opacity: 0.72, marginTop: 30, lineHeight: 1.4 }}>
          Pick every match. Beat your friends. A Monte Carlo model picks alongside you.
        </div>
      </div>
    ),
    size,
  );
}
