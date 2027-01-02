import {useId} from 'react';

// The mark above "What shall we look at?" on an empty chat: a big four-point star and a small one, drawn in
// OpenPencil, in a violet-to-blue gradient. It stands for nothing in particular, so it suits any client.
// Every chat draws its own copy and the hidden ones are not displayed, and a browser may skip a gradient that a
// hidden picture owns, so each copy defines the gradient it uses (its own id; useId adds colons, so they are removed).
export function Spark() {
  const id = `spark-${useId().replace(/:/g, '')}`;
  return (
    <svg className="hero-spark" viewBox="0 0 120 120" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#a78bfa" />
          <stop offset="1" stopColor="#38bdf8" />
        </linearGradient>
      </defs>
      <path d="M56 10 C60 42 76 56 106 60 C76 64 60 78 56 110 C52 78 36 64 6 60 C36 56 52 42 56 10 Z" fill={`url(#${id})`} />
      <path
        d="M98 14 C99.5 24 104 28 114 29.5 C104 31 99.5 35 98 45 C96.5 35 92 31 82 29.5 C92 28 96.5 24 98 14 Z"
        fill={`url(#${id})`}
        opacity="0.8"
      />
    </svg>
  );
}
