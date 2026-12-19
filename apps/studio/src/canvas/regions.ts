/**
 * Background, company hulls and domain regions. Ported from
 * reference/ontaix-studio-reference.html lines 342-344 (`background`), 350-376
 * (`drawCompanies`, `drawDomains`).
 */
import { hex, mix } from './colour';
import { FONT_SANS, themedColour, token } from '../design/tokens';
import { t } from '../i18n/i18n';
import { OFFS } from './constants';
import { hull, type Pt } from './hulls';
import { shown, type SceneState } from './state';
import type { Company, Domain, Node } from './types';
import { CX, type View } from './view';

export function background(v: View): void {
  const { ctx, TH, W, H } = v;
  ctx.setTransform(v.DPR, 0, 0, v.DPR, 0, 0);
  ctx.fillStyle = TH.bg;
  ctx.fillRect(0, 0, W, H);
  const g = ctx.createRadialGradient(CX(v), H * 0.45, 0, CX(v), H * 0.45, Math.max(W, H) * 0.7);
  g.addColorStop(0, hex(token('--accent'), 0.04));
  g.addColorStop(0.6, hex(token('--link'), 0.025));
  g.addColorStop(1, `rgba(${TH.CHIP},0)`);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  const vg = ctx.createRadialGradient(CX(v), H / 2, Math.min(W, H) * 0.35, CX(v), H / 2, Math.max(W, H) * 0.75);
  vg.addColorStop(0, `rgba(${TH.CHIP},0)`);
  vg.addColorStop(1, TH.vignette);
  ctx.fillStyle = vg;
  ctx.fillRect(0, 0, W, H);
}

/** Prepares the half-resolution layer in the current world transform; false when too small. */
export function beginLayer(v: View): boolean {
  const { canvas, off, octx, ctx } = v;
  const w = Math.max(1, Math.round(canvas.width * OFFS)),
    h = Math.max(1, Math.round(canvas.height * OFFS));
  if (off.width !== w || off.height !== h) {
    off.width = w;
    off.height = h;
  }
  if (w < 2 || h < 2) return false;
  octx.setTransform(1, 0, 0, 1, 0, 0);
  octx.clearRect(0, 0, w, h);
  const m = ctx.getTransform();
  octx.setTransform(m.a * OFFS, m.b * OFFS, m.c * OFFS, m.d * OFFS, m.e * OFFS, m.f * OFFS);
  return true;
}

function fillHull(octx: CanvasRenderingContext2D, pts: Pt[], pad: number, col: string): void {
  octx.beginPath();
  if (pts.length === 1) {
    octx.arc(pts[0][0], pts[0][1], 1, 0, 6.283);
  } else {
    octx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) octx.lineTo(pts[i][0], pts[i][1]);
    octx.closePath();
  }
  octx.lineJoin = 'round';
  octx.lineCap = 'round';
  octx.lineWidth = pad * 2;
  octx.strokeStyle = col;
  octx.stroke();
  octx.fillStyle = col;
  octx.fill();
}

/** Draws the half-resolution layer over the canvas at `alpha`. */
export function compositeLayer(v: View, alpha: number, smooth: boolean): void {
  const { ctx, off, canvas } = v;
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = alpha;
  if (smooth) ctx.imageSmoothingEnabled = true;
  ctx.drawImage(off, 0, 0, canvas.width, canvas.height);
  ctx.restore();
}

export function drawCompanies(s: SceneState, v: View, _t: number): void {
  if (!beginLayer(v)) return;
  const { ctx, octx, TH } = v;
  const pad = 175;
  const heads: [Company, Node[], number, number][] = [];
  const bare: Company[] = [];
  let any = false;
  for (const c of s.companies) {
    const members = s.nodes.filter((n) => n.company === c && !n.dying && shown(n) && n.kind !== 'source');
    if (!members.length) {
      if (!c.hidden) bare.push(c);
      continue;
    }
    any = true;
    const pts = hull(members.map((n) => [n.x, n.y] as Pt));
    fillHull(octx, pts, pad, TH.hull);
    heads.push([c, members, Math.min(...members.map((n) => n.y)), members.reduce((a, n) => a + n.x, 0) / members.length]);
  }
  if (any) compositeLayer(v, TH.hullA, false);
  const k = companyHeadScale(s.cam.s);
  for (const [c, members, minY, cx] of heads) {
    const title = c.name.toUpperCase();
    const subtitle = companySubtitle(s, c, members);
    ctx.textAlign = 'center';
    ctx.fillStyle = `rgba(${TH.INK},0.95)`;
    ctx.font = `600 ${companyHeadPx(15, s.cam.s)}px ${FONT_SANS}`;
    ctx.fillText(title, insideCanvas(ctx, v, s.cam.s, title, cx), minY - pad - 8 - Math.round(18 * k));
    ctx.fillStyle = `rgba(${TH.INK2},0.85)`;
    ctx.font = `300 ${companyHeadPx(11, s.cam.s)}px ${FONT_SANS}`;
    ctx.fillText(subtitle, insideCanvas(ctx, v, s.cam.s, subtitle, cx), minY - pad - 8);
  }
  // An ontology with no concept has no region: its name and subtitle stand at its centre, by the same rules.
  for (const c of bare) {
    const title = c.name.toUpperCase();
    const subtitle = companySubtitle(s, c, []);
    ctx.textAlign = 'center';
    ctx.fillStyle = `rgba(${TH.INK},0.95)`;
    ctx.font = `600 ${companyHeadPx(15, s.cam.s)}px ${FONT_SANS}`;
    ctx.fillText(title, insideCanvas(ctx, v, s.cam.s, title, c.x), c.y - Math.round(2 * k));
    ctx.fillStyle = `rgba(${TH.INK2},0.85)`;
    ctx.font = `300 ${companyHeadPx(11, s.cam.s)}px ${FONT_SANS}`;
    ctx.fillText(subtitle, insideCanvas(ctx, v, s.cam.s, subtitle, c.x), c.y + Math.round(16 * k));
  }
}

/** Room kept between a name over an ontology and the edge of the canvas, in pixels on screen. */
const HEAD_EDGE = 8;

/**
 * The centre at which a line of the name over an ontology, in the context's font, lies wholly
 * inside the canvas: its own centre `x` when it fits there, else moved in from the edge it
 * crosses, or the middle of the canvas when it is wider than the canvas. At low zoom, on a narrow
 * canvas, Fit can place an ontology close to an edge while its name keeps a readable size.
 */
function insideCanvas(ctx: CanvasRenderingContext2D, v: View, zoom: number, text: string, x: number): number {
  const [left, , right] = v.world;
  if (right <= left) return x;
  const half = ctx.measureText(text).width / 2 + HEAD_EDGE / zoom;
  if (right - left <= 2 * half) return (left + right) / 2;
  return Math.min(Math.max(x, left + half), right - half);
}

/** The least scale on screen of the name over an ontology: 13.5 px for its 15 px title, 9.9 px for its subtitle. */
export const COMPANY_HEAD_FLOOR = 0.9;

/**
 * The world scale of the name and the subtitle over an ontology at the zoom `s`: the same size on
 * screen from 50% up, smaller with the camera below 50%, but never under `COMPANY_HEAD_FLOOR` on
 * screen, so the name of every ontology Fit frames, at any zoom, can be read.
 */
export function companyHeadScale(s: number): number {
  return Math.max(1 / Math.max(s, 0.5), COMPANY_HEAD_FLOOR / s);
}

/**
 * The font size in the world, in whole pixels, of a line of the name over an ontology whose size
 * is `base` at 100%, at the zoom `s`: rounded, and rounded up where rounding would draw it under
 * its least size on screen.
 */
export function companyHeadPx(base: number, s: number): number {
  return Math.max(Math.round(base * companyHeadScale(s)), Math.ceil(base * COMPANY_HEAD_FLOOR / s));
}

export function drawDomains(s: SceneState, v: View, _t: number): void {
  if (!beginLayer(v)) return;
  const { ctx, octx, TH } = v;
  const pad = 86;
  const headers: [Domain, Node[], number, number][] = [];
  let any = false;
  for (const d of s.DOMAINS) {
    if (d.hidden || d.company.hidden) continue;
    const members = s.nodes.filter((n) => n.domain === d && !n.dying);
    if (!members.length) continue;
    any = true;
    const pts = hull(members.map((n) => [n.x, n.y] as Pt));
    const dc = themedColour(d.color);
    const col = s.domainFocus === d ? dc : s.domainFocus ? mix(dc, TH.bg, 0.55) : dc;
    fillHull(octx, pts, pad, col);
    if (s.cam.s > 0.4)
      headers.push([d, members, Math.min(...members.map((n) => n.y)), members.reduce((a, n) => a + n.x, 0) / members.length]);
  }
  if (any) compositeLayer(v, s.domainFocus ? TH.domFocusA : TH.domA, true);
  for (const [d, members, minY, cx] of headers) {
    ctx.textAlign = 'center';
    ctx.fillStyle = hex(themedColour(d.color), 0.95);
    ctx.font = `500 12.5px ${FONT_SANS}`;
    ctx.fillText((s.companies.length > 1 ? d.company.name + ' · ' : '') + d.name.toUpperCase(), cx, minY - pad - 18);
    ctx.fillStyle = `rgba(${TH.INK2},0.85)`;
    ctx.font = `300 10.5px ${FONT_SANS}`;
    ctx.fillText(domainSubtitle(s, d, members), cx, minY - pad - 3);
  }
}

/**
 * The line under the name of a domain product: its version and its concepts, what awaits approval,
 * and with Data coverage how many have data. A domain product has no owner in wave 0, so none is named.
 */
export function domainSubtitle(s: SceneState, d: Domain, members: Node[]): string {
  const pending = members.filter((n) => n.pending).length;
  const bound = members.filter((n) => n.bound).length;
  return (
    t('canvas.domain.subVersion', { version: d.version.toFixed(1), n: members.length - pending }) +
    (pending ? t('canvas.domain.pending', { n: pending }) : '') +
    (s.COVERAGE ? t('canvas.domain.bound', { bound, total: members.length }) : '')
  );
}

/**
 * The line under the name of an ontology: the count of its domain products, every one the server
 * knows as the inspector lists them, with concepts or not; the count of its concepts drawn; and
 * with Data coverage the share of concepts with data. Data sources are not on the canvas.
 */
export function companySubtitle(s: SceneState, c: Company, members: Node[]): string {
  const concepts = members.filter((n) => n.kind === 'concept').length;
  const bound = members.filter((n) => n.bound).length;
  const domains = c.domains.filter((d) => !!d.sid).length;
  const coverage = s.COVERAGE ? t('canvas.company.bound', { pct: concepts ? Math.round((bound / concepts) * 100) : 0 }) : '';
  return t('canvas.company.sub', { domains, concepts }) + coverage;
}
