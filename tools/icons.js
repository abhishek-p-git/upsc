// Draws assets/icon-*.png (the app icons). Run only when the icon changes: NODE_PATH=$(npm root -g) node tools/icons.js
const { chromium } = require('playwright'), path = require('path'), OUT = path.join(__dirname, '..', 'assets');
const dot = (x, on) => `<circle cx="${x}" cy="352" r="38"${on ? ' fill="#FFE36E" stroke="#FFE36E"' : ''}/>`;
const svg = (r, k) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="100%" height="100%"><rect width="512" height="512" rx="${r}" fill="#2348C9"/>` +
  `<g transform="translate(256 256) scale(${k}) translate(-256 -256)"><text x="256" y="252" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="150" letter-spacing="-4" fill="#fff">UPSC</text>` +
  `<g fill="none" stroke="#fff" stroke-width="12">${dot(112)}${dot(208)}${dot(304, true)}${dot(400)}</g></g></svg>`;
(async () => {
  const b = await chromium.launch(), p = await b.newPage();
  for (const [name, size, r, k] of [['icon-192', 192, 96, .92], ['icon-512', 512, 96, .92], ['icon-mask-512', 512, 0, .76], ['icon-180', 180, 0, .9]]) {
    await p.setViewportSize({ width: size, height: size });
    await p.setContent(`<style>*{margin:0}body{width:${size}px;height:${size}px;background:transparent}</style>${svg(r, k)}`);
    await p.waitForTimeout(150);
    await p.screenshot({ path: path.join(OUT, name + '.png'), omitBackground: true });
  }
  await b.close();
})();
