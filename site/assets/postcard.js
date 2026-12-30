// A postcard of the visitor's camp (site/README.md, "Without internet"): the night of the camp's page with their tents, the
// icon of each homebrew for a flag. It is drawn here, on a canvas, from what the page already shows; nothing leaves the
// browser but the image, where its owner sends it.
const WIDTH = 1500, HEIGHT = 1000, EDGE = 34;
export const MOST = 12;             // tents; with more homebrews, the last place says how many are left
const LINE = 5;                     // tents on one row; with more, two rows
const TENT = "M1 30Q14 19 20 4Q26 19 39 30Z", LIGHT = "M13.4 30Q18.4 21 20 11Q21.6 21 26.6 30Z";
const HOST = "bivouac.boreale.dev";

/** The tents of a card: [[place, …], …], the row behind first; each {at, x, y, wide}, `at` its homebrew's place. */
export const places = (many) => {
  const shown = Math.min(many, MOST);
  const rows = shown > LINE ? [Math.floor(shown / 2), Math.ceil(shown / 2)] : [shown];
  let at = 0;
  return rows.map((held, row) => {
    const back = rows.length > 1 && !row;
    const cell = Math.min(270, (WIDTH - 2 * EDGE - (back ? 260 : 80)) / held);
    const wide = Math.min(cell * 0.78, back ? 150 : rows.length > 1 ? 176 : 212);
    return Array.from({ length: held }, (_, one) => ({ at: at++, x: WIDTH / 2 + (one - (held - 1) / 2) * cell, y: rows.length === 1 ? 790 : back ? 640 : 858, wide, cell }));
  });
};

const picture = (address) => new Promise((done) => {
  const image = new Image();
  // The icons are served apart (docs/assets.md): asked for as another site's, or the canvas could not be saved.
  image.crossOrigin = "anonymous";
  image.onload = () => done(image);
  image.onerror = () => done(null);
  image.src = address;
});
// A homebrew's icon, or its category's drawing in its colours, as the page has it.
const flag = async (tile) => {
  if (tile?.matches(".standin")) {
    const [, camp] = /url\("(.+)"\)/.exec(getComputedStyle(tile).backgroundImage) ?? [];
    return { initial: tile.dataset.initial, image: camp ? await picture(camp) : null, ground: "#e8eef7" };
  }
  if (!tile?.matches("img, svg")) return null;
  if (tile.matches("img")) return { image: await picture(tile.src), ground: "#e8eef7" };
  const { color, backgroundColor } = getComputedStyle(tile);
  const drawing = tile.cloneNode(true);
  for (const [name, value] of [["xmlns", "http://www.w3.org/2000/svg"], ["width", 112], ["height", 112], ["color", color]]) drawing.setAttribute(name, value);
  drawing.removeAttribute("class");
  return { image: await picture(`data:image/svg+xml,${encodeURIComponent(new XMLSerializer().serializeToString(drawing))}`), ground: backgroundColor };
};
const shorter = (pen, text, wide) => {
  if (pen.measureText(text).width <= wide) return text;
  let cut = [...text];
  while (cut.length > 1 && pen.measureText(`${cut.join("")}…`).width > wide) cut = cut.slice(0, -1);
  return `${cut.join("").trimEnd()}…`;
};

/** Draws it: `homes`, [{name, lit, tile}]; `words`, {title, said, day}; `land`, the drawing behind the camp's page; `mark`, the site's. */
export async function draw(canvas, { homes, words, land, mark }) {
  const pen = canvas.getContext("2d");
  const styles = getComputedStyle(document.documentElement);
  const [display, body] = ["--display", "--body"].map((name) => styles.getPropertyValue(name).trim() || "sans-serif");
  const rows = places(homes.length);
  const left = homes.length - MOST + 1;            // those the last place stands for, when there are more
  const [stamp, ...flags] = await Promise.all([picture(mark), ...homes.slice(0, MOST).map(({ tile }) => flag(tile)),
    document.fonts.load(`600 80px ${display}`).catch(() => {}), document.fonts.load(`500 28px ${body}`).catch(() => {})]);
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const box = (x, y, wide, high, round) => { pen.beginPath(); pen.roundRect(x, y, wide, high, round); };

  // The card, and the night in it.
  pen.fillStyle = "#f7f4ec";
  pen.fillRect(0, 0, WIDTH, HEIGHT);
  pen.save();
  box(EDGE, EDGE, WIDTH - 2 * EDGE, HEIGHT - 2 * EDGE, 20);
  pen.clip();
  const night = pen.createLinearGradient(0, 0, 0, 720);
  night.addColorStop(0, "#081430");
  night.addColorStop(1, "#264a7e");
  pen.fillStyle = night;
  pen.fillRect(0, 0, WIDTH, HEIGHT);
  pen.save();
  pen.translate(0, 210);
  pen.scale(WIDTH / 1440, 1.16);
  pen.fillStyle = "rgb(255 255 255 / 0.6)";
  for (const star of land.querySelectorAll("circle")) { pen.beginPath(); pen.arc(...["cx", "cy", "r"].map((name) => Number(star.getAttribute(name))), 0, 7); pen.fill(); }
  for (const [name, colour] of [[".k-far", "#17305a"], [".k-near", "#102345"]]) { pen.fillStyle = colour; pen.fill(new Path2D(land.querySelector(name).getAttribute("d"))); }
  pen.restore();
  const ground = 600;
  pen.fillStyle = "#0e1d38";
  pen.beginPath();
  pen.moveTo(0, ground + 26);
  pen.quadraticCurveTo(WIDTH / 2, ground - 26, WIDTH, ground + 26);
  pen.lineTo(WIDTH, HEIGHT);
  pen.lineTo(0, HEIGHT);
  pen.fill();

  // The tents: lit when the homebrew is, its icon for a flag, its name at its foot.
  for (const { at, x, y, wide, cell } of rows.flat()) {
    const high = wide * 0.75, rest = left > 1 && at === MOST - 1, home = homes[at];
    pen.save();
    pen.translate(x - wide / 2, y - high);
    pen.scale(wide / 40, wide / 40);
    if (home.lit && !rest) {
      const glow = pen.createRadialGradient(20, 27, 0, 20, 27, 27);
      glow.addColorStop(0, "rgb(255 201 131 / 0.3)");
      glow.addColorStop(1, "rgb(255 201 131 / 0)");
      pen.fillStyle = glow;
      pen.fillRect(-7, 0, 54, 54);
    }
    pen.fillStyle = home.lit || rest ? "#8ea6d0" : "#5b7199";
    pen.fillRect(19.3, rest ? 0 : -9, 1.4, rest ? 6 : 15);
    pen.fillStyle = home.lit && !rest ? "#4e6ca2" : "#2f466f";
    pen.fill(new Path2D(TENT));
    if (home.lit && !rest) { pen.fillStyle = "#ffc983"; pen.fill(new Path2D(LIGHT)); }
    pen.restore();
    const { image, initial, ground: under } = (!rest && flags[at]) || {};
    if (initial) {
      // A homebrew without an icon: the camp of its category, stitched round, and its initial, as on the page.
      const side = wide * 0.33, left = x + wide * 0.03, top = y - high - wide * 0.225;
      pen.save();
      box(left, top, side, side, side * 0.24);
      pen.clip();
      pen.fillStyle = under;
      pen.fillRect(left, top, side, side);
      if (image) pen.drawImage(image, left, top, side, side);
      box(left + side * 0.05, top + side * 0.05, side * 0.9, side * 0.9, side * 0.2);
      pen.setLineDash([side * 0.07, side * 0.05]);
      pen.strokeStyle = "rgb(255 255 255 / 0.85)";
      pen.lineWidth = 2;
      pen.stroke();
      pen.beginPath();
      pen.arc(left + side * 0.755, top + side * 0.755, side * 0.165, 0, 2 * Math.PI);
      pen.fillStyle = "#fff";
      pen.fill();
      pen.textAlign = "center";
      pen.fillStyle = "#0e1a33";
      pen.font = `700 ${Math.round(side * 0.22)}px ${display}`;
      pen.fillText(initial, left + side * 0.755, top + side * 0.83);
      pen.restore();
    } else if (image) {
      const side = wide * 0.33, top = y - high - wide * 0.225;
      pen.save();
      box(x + wide * 0.03, top, side, side, side * 0.24);
      pen.clip();
      if (under) { pen.fillStyle = under; pen.fillRect(x, top, side * 2, side); }
      const fit = Math.min(side / image.width, side / image.height);
      pen.drawImage(image, x + wide * 0.03 + (side - image.width * fit) / 2, top + (side - image.height * fit) / 2, image.width * fit, image.height * fit);
      pen.restore();
    }
    pen.textAlign = "center";
    pen.fillStyle = "#eef3fb";
    pen.font = `500 ${cell < 215 ? 24 : 27}px ${body}`;
    pen.fillText(shorter(pen, rest ? `+${left}` : home.name, cell - 16), x, y + 38);
  }

  // What it is, on the sky.
  pen.textAlign = "left";
  pen.font = `600 84px ${display}`;
  pen.fillStyle = "#eef3fb";
  pen.fillText(words.title, EDGE + 56, 172, 880);
  pen.font = `500 32px ${body}`;
  pen.fillStyle = "#c3d0e6";
  pen.fillText(words.said, EDGE + 58, 226, 880);
  pen.textAlign = "right";
  pen.font = `500 26px ${body}`;
  pen.fillText(HOST, WIDTH - EDGE - 40, HEIGHT - EDGE - 26);

  // A stamp with the site's mark, its edge cut in small rounds, and the day it left.
  const wide = 184, high = 218, x = WIDTH - EDGE - 48 - wide, y = EDGE + 48, tooth = wide / 12;
  pen.save();
  pen.fillStyle = "#f7f4ec";
  pen.fillRect(x, y, wide, high);
  pen.beginPath();
  for (let one = 0; one <= 12; one += 1) for (const side of [0, high]) { pen.moveTo(x + one * tooth, y + side); pen.arc(x + one * tooth, y + side, tooth * 0.3, 0, 7); }
  for (let one = 1; one < 14; one += 1) for (const side of [0, wide]) { pen.moveTo(x + side, y + (one * high) / 14); pen.arc(x + side, y + (one * high) / 14, tooth * 0.3, 0, 7); }
  pen.fillStyle = night;
  pen.fill();
  pen.restore();
  pen.fillStyle = "#16294c";
  pen.fillRect(x + 16, y + 16, wide - 32, high - 32);
  if (stamp) pen.drawImage(stamp, x + wide / 2 - 64, y + 28, 128, 128);
  pen.textAlign = "center";
  pen.fillStyle = "#eef3fb";
  pen.font = `600 21px ${display}`;
  pen.fillText("Bivouac", x + wide / 2, y + high - 32);
  pen.strokeStyle = pen.fillStyle = "rgb(238 243 251 / 0.82)";
  pen.lineWidth = 3;
  const [cx, cy] = [x - 64, y + 128];
  for (const round of [76, 60]) { pen.beginPath(); pen.arc(cx, cy, round, 0, 7); pen.stroke(); }
  for (let one = -1; one <= 1; one += 1) {
    pen.beginPath();
    pen.moveTo(cx + 78, cy + one * 22);
    for (let wave = 0; wave < 5; wave += 1) pen.quadraticCurveTo(cx + 78 + wave * 30 + 15, cy + one * 22 + (wave % 2 ? 11 : -11), cx + 78 + (wave + 1) * 30, cy + one * 22);
    pen.stroke();
  }
  pen.font = `600 25px ${body}`;
  for (const [row, line] of words.day.entries()) pen.fillText(line, cx, cy + 9 + (row - (words.day.length - 1) / 2) * 29, 104);
  pen.restore();
}
