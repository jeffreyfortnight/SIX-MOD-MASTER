import sharp from "sharp";
import { Mp3Encoder } from "@breezystack/lamejs";
import fs from "node:fs";
const src = sharp("public/albums.jpg").resize(900, 600);
const sheet = await src.png().toBuffer();
for (let i = 0; i < 6; i++)
  await sharp(sheet)
    .extract({
      left: (i % 3) * 300 + 6,
      top: Math.floor(i / 3) * 300 + 6,
      width: 288,
      height: 288,
    })
    .resize(180)
    .toFile(`public/art${i}.jpg`);
await sharp("public/chaos.jpg").resize(512).toFile("public/icon.png");
const dust = Buffer.alloc(512 * 512);
for (let i = 0; i < dust.length; i++) dust[i] = Math.random() * 255;
await sharp(dust, { raw: { width: 512, height: 512, channels: 1 } })
  .jpeg()
  .toFile("public/dust.jpg");
let rate = 24000,
  tau = 2 * Math.PI;
for (let k = 0; k < 6; k++) {
  const encoder = new Mp3Encoder(1, rate, 48),
    data = [],
    beat = 60 / [122, 107, 135, 95, 141, 116][k],
    len = beat * [96, 96, 128, 80, 112, 96][k],
    base = [55, 65.4, 49, 73.42, 61.73, 58.27][k];
  const notes = [0, 7, 12, 15, 19, 15, 10, 7, 0, 3, 12, 7, 17, 15, 12, 7],
    roots = [0, -4, 3, -2, -5, -2, 0, 3];
  for (let p = 0; p < len * rate; p += 1152) {
    const buffer = new Int16Array(1152);
    for (let j = 0; j < 1152; j++) {
      let t = (p + j) / rate,
        b = t / beat,
        h = (b % 1) * beat,
        step = (b * 4) | 0,
        u = h % (beat / 4),
        s = ((b + 1) % 2) * beat,
        bar = (b / 4) | 0;
      let f = base * 2 ** (roots[(bar + k) % 8] / 12),
        n = f * 2 ** (notes[(step * (k * 2 + 1) + k) % 16] / 12) * 4;
      const sin = Math.sin,
        exp = Math.exp,
        noise = Math.random() - 0.5;
      let kick = sin(tau * (48 * h - 2 * exp(-h * 40))) * exp(-h * 13),
        snare = (noise + sin(1190 * s) * 0.4) * exp(-s * 22),
        hat = noise * exp(-u * 83);
      let bass =
        (sin(tau * f * h) + 0.22 * sin(tau * f * h * 3)) *
        exp(-h * 3) *
        Math.min(1, h * 25);
      let lead =
        sin(tau * n * u + 0.6 * sin(2 * tau * n * u)) *
        exp(-u * 17) *
        Math.min(1, u * 180) *
        (step % 3 === 1 ? 0.45 : 1);
      let pad =
        (sin(tau * f * 2 * t) +
          sin(tau * 3 * f * t) +
          sin(tau * 2.002 * f * t)) *
        sin((Math.PI * (b % 4)) / 4);
      buffer[j] =
        Math.tanh(
          kick * 0.82 +
            snare * 0.45 +
            hat * 0.34 +
            bass * 0.64 +
            lead * (bar % 8 === 6 ? 0 : 0.28) +
            pad * 0.1,
        ) *
        26600 *
        Math.max(0, Math.min(1, t * 20, (len - t) * 0.7));
    }
    data.push(Buffer.from(encoder.encodeBuffer(buffer)));
  }
  data.push(Buffer.from(encoder.flush()));
  fs.writeFileSync(`public/demo${k}.mp3`, Buffer.concat(data));
}
