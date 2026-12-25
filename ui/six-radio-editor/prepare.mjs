// Generates the clean SIX RADIO EDITOR application icon (public/icon.png) from the SIX logo mark.
// The old demo track/cover generator is removed: SIX Radio Editor ships with no bundled music or demo art.
import sharp from "sharp";

const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
  <rect x="8" y="8" width="496" height="496" rx="108" fill="#0d101b"/>
  <rect x="8" y="8" width="496" height="496" rx="108" fill="none" stroke="#2a3047" stroke-width="10"/>
  <g transform="translate(36,118) scale(4.4)">
    <path d="M1 54L23 49 14 49 78 40 56 46 96 41 71 48 82 48 9 59 27 54Z" fill="#ff2585"/>
    <path d="M43 8L37 18 38 15Q26 16 17 23Q41 20 33 33Q26 44 1 49L6 44 1 46 7 36 8 39Q18 37 23 32Q-2 36 8 23L4 25Q15 11 43 8ZM48 10L59 6 41 43 32 45 35 39 31 43ZM58 9L70 5 72 16 94 1 85 10 100 3 76 25 87 43 73 38 68 30 43 49 49 41 44 43 64 22Z" fill="#ffffff"/>
  </g>
  <rect x="96" y="398" width="320" height="18" rx="9" fill="#ff2585"/>
  <rect x="186" y="432" width="140" height="8" rx="4" fill="#49e7ee"/>
</svg>`;

await sharp(Buffer.from(svg)).png().toFile("public/icon.png");
console.log("public/icon.png written (SIX logo mark)");
