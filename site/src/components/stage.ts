/** The living sky. <sky-stage> comes from the server with a finished picture and moves from here on.
 *  It answers to stage.show({...}), and tells what it shows with the event "sky". */
import { layers } from '../lib/scene.ts';
import { paint, css, FALLS, type FallKind, type Paint, type Region, type Rgb, type Sky } from '../lib/sky.ts';
import { clockText } from '../lib/clock.ts';

export interface Look { id: string; name: Record<'en' | 'de', string>; about: Record<'en' | 'de', string>; sky: Sky; region: Region; hour: number; who: string }
export interface Wish { look?: string; hour?: number; region?: Region; seconds?: number }
interface Grain { x: number; y: number; s: number; kind: FallKind; turn: number }

let looks: Promise<Map<string, Look>> | undefined;
export const allLooks = (): Promise<Map<string, Look>> => (looks ??= fetch(document.querySelector<HTMLElement>('sky-stage')!.dataset.skies!)
  .then((answer) => { if (!answer.ok) throw new Error(String(answer.status)); return answer.json() as Promise<Look[]>; }).then((list) => new Map(list.map((one) => [one.id, one]))));

const calm = matchMedia('(prefers-reduced-motion: reduce)');
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const parts = (c: string): Rgb => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16) / 255) as Rgb;
const ease = (t: number) => t * t * (3 - 2 * t);
const MOST: Record<FallKind, number> = { rain: 260, snow: 200, dust: 120, pollen: 90 };

export class SkyStage extends HTMLElement {
  hour = 12; region: Region = 'grass'; look = 'clear'; frozen = false;
  private sky!: Sky; private old?: Sky; private blend = 1; private blendFor = 1;
  private from = 12; private way = 0; private trip = 1; private tripFor = 1;
  private speed = 0; private loop?: [number, number]; private back = false;
  private canvas!: HTMLCanvasElement; private pen!: CanvasRenderingContext2D; private grains: Grain[] = [];
  private seen = false; private last = 0; private coloured = 0; private slow = 0; private dirty = true; private now?: Paint; private then?: Paint;
  private bolts: SVGElement[] = []; private glare!: HTMLElement; private flash = 0; private nextFlash = 3; private running = 0;

  connectedCallback() {
    const { hour, region, look, sky } = this.dataset;
    this.hour = Number(hour); this.region = region as Region; this.look = look!; this.sky = JSON.parse(sky!) as Sky;
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'sk-canvas';
    this.glare = document.createElement('div');
    this.glare.className = 'sk-glare';
    this.append(this.canvas, this.glare);
    this.pen = this.canvas.getContext('2d')!;
    new ResizeObserver(() => this.fit()).observe(this);
    new IntersectionObserver(([entry]) => { this.seen = entry.isIntersecting; this.seen ? this.wake() : this.finish(); }).observe(this);
    document.addEventListener('visibilitychange', () => (document.hidden ? this.finish() : this.wake()));
    calm.addEventListener('change', () => this.wake());
    this.classList.add('alive');
    this.fit();
  }

  private fit() {
    const scale = Math.min(devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(this.clientWidth * scale); this.canvas.height = Math.round(this.clientHeight * scale);
    this.pen.setTransform(scale, 0, 0, scale, 0, 0);
    this.dirty = true; this.wake();
  }

  async show(wish: Wish) {
    const seconds = calm.matches ? 0 : wish.seconds ?? 1.2;
    if (wish.look !== undefined && wish.look !== this.look) {
      const next = (await allLooks()).get(wish.look);
      if (!next) return;
      this.old = this.blend < 1 ? this.old : this.sky; this.sky = next.sky; this.look = next.id;
      this.blend = 0; this.blendFor = Math.max(seconds, 0.001);
    }
    if (wish.region !== undefined && wish.region !== this.region) this.move(wish.region);
    if (wish.hour !== undefined) {
      this.from = this.hour; this.way = ((wish.hour - this.hour + 36) % 24) - 12;
      if (seconds > 2 && this.way < 0) this.way += 24;                       // a long way goes forward, like a day
      this.trip = 0; this.tripFor = Math.max(seconds, 0.001); this.speed = 0; this.loop = undefined;
    }
    this.dirty = true;
    this.seen && !document.hidden ? this.wake() : this.finish();
  }

  /** Out of sight nothing moves, but the clock below may still be read: so it goes to the end of the way at once. */
  private finish() {
    if (this.trip < 1) { this.trip = 1; this.hour = (this.from + this.way + 48) % 24; }
    this.blend = 1; this.dirty = false;
    this.colour();
  }

  /** The hand on the bar. */
  pull(hour: number) { this.trip = 1; this.speed = 0; this.loop = undefined; this.hour = hour; this.dirty = true; this.seen ? this.wake() : this.finish(); }
  /** hours per second; with a loop it goes to and fro */
  run(speed: number, loop?: [number, number]) { this.speed = speed; this.loop = loop; this.back = false; this.freeze(false); if (loop) { this.hour = loop[0]; } this.wake(); }
  freeze(on: boolean) { this.frozen = on; this.classList.toggle('frozen', on); this.wake(); this.tell(); }

  private move(region: Region) {
    this.region = region;
    const near = this.querySelector('.near')!, { land, front, spin } = layers(region, this.sky.c > 0.7, this.hasAttribute('data-crew'), near.classList.contains('wide'));
    near.innerHTML = land + front; this.querySelector('.spin')!.innerHTML = spin;                 // only our own fixed names go in here
  }

  private wake() {
    if (!this.running && this.isConnected && this.seen && !document.hidden) { this.last = performance.now(); this.running = requestAnimationFrame((t) => this.frame(t)); }
  }

  private frame(time: number) {
    this.running = 0;
    if (!this.seen || document.hidden) return;
    const passed = Math.min((time - this.last) / 1000, 0.1);
    this.slow = time - this.last > 90 ? this.slow + 1 : 0;
    this.last = time;
    if (this.slow > 1) {                      // a device that cannot follow gets the finished picture at once instead of a slide show
      this.finish(); this.slow = 0;
    }
    const moving = this.blend < 1 || this.trip < 1;
    if (this.blend < 1) { this.blend = Math.min(1, this.blend + passed / this.blendFor); this.dirty = true; }
    if (this.trip < 1) { this.trip = Math.min(1, this.trip + passed / this.tripFor); this.hour = (this.from + this.way * ease(this.trip) + 24) % 24; this.dirty = true; }
    if (this.speed && !this.frozen && !moving) this.tick(passed);
    if (this.dirty && (time - this.coloured > 40 || !moving)) { this.coloured = time; this.dirty = false; this.colour(); }      // new colours paint everything: 25 times a second will do
    const still = calm.matches || this.frozen;
    this.fall(still ? 0 : passed);
    if (!still || moving || this.dirty) this.running = requestAnimationFrame((t) => this.frame(t));
  }

  private tick(passed: number) {
    if (!this.loop) this.hour = (this.hour + this.speed * passed + 24) % 24;
    else {
      const [start, end] = this.loop, span = (end - start + 24) % 24;
      let place = ((this.hour - start + 24) % 24) + (this.back ? -1 : 1) * this.speed * passed;
      if (place >= span) { place = span; this.back = true; } else if (place <= 0 || place > 23.9) { place = 0; this.back = false; }
      this.hour = (start + place) % 24;
    }
    this.dirty = true;
  }

  private colour() {
    this.now = paint(this.sky, this.hour, this.region);
    this.then = this.old && this.blend < 1 ? paint(this.old, this.hour, this.region) : undefined;
    const t = ease(this.blend);
    for (const [key, value] of Object.entries(this.now.vars)) {
      const before = this.then?.vars[key];
      this.style.setProperty('--' + key, before === undefined ? value : value[0] === '#' ? css(parts(before).map((v, i) => lerp(v, parts(value)[i], t)) as Rgb) : String(lerp(Number(before), Number(value), t)));
    }
    this.classList.toggle('dark', this.now.dark);
    const heavy = this.sky.c > 0.7;
    for (const one of this.querySelectorAll('.sk-clouds')) one.setAttribute('href', heavy ? '#sk-overcast' : '#sk-clouds');
    this.tell();
  }

  private tell() { this.dispatchEvent(new CustomEvent('sky', { detail: { hour: this.hour, look: this.look, region: this.region, frozen: this.frozen, text: clockText(this.hour) } })); }

  /** What falls, drawn over the land. */
  private fall(passed: number) {
    const { pen, clientWidth: w, clientHeight: h } = this, now = this.now, t = ease(this.blend);
    if (!now) return;
    pen.clearRect(0, 0, w, h);
    const wind = lerp(this.then?.wind ?? now.wind, now.wind, t), size = Math.max(0.7, Math.min(1.5, w / 1300)), room = Math.min(1.3, (w * h) / 900000);
    const party = now.falls.length > 3;
    for (const kind of FALLS) {
      const fresh = now.falls.find((f) => f.kind === kind), gone = this.then?.falls.find((f) => f.kind === kind);
      const amount = lerp(gone?.amount ?? 0, fresh?.amount ?? 0, this.then ? t : 1), colour = (fresh ?? gone)?.colour;
      const own = this.grains.filter((g) => g.kind === kind), wanted = Math.round(MOST[kind] * Math.min(1.5, amount) * room);
      while (own.length < wanted) { const g = { x: Math.random() * w, y: Math.random() * h, s: 0.5 + Math.random(), kind, turn: Math.random() * 6.3 }; own.push(g); this.grains.push(g); }
      if (own.length > wanted) { const drop = new Set(own.splice(wanted)); this.grains = this.grains.filter((g) => !drop.has(g)); }
      if (!colour || !own.length) continue;
      pen.strokeStyle = pen.fillStyle = css(colour); pen.lineCap = 'round';
      if (kind === 'rain') {
        const slant = -0.12 - wind * 0.42;
        for (const near of [0, 1]) {
          pen.globalAlpha = near ? 0.9 : 0.5; pen.lineWidth = (near ? 2.6 : 1.5) * size; pen.beginPath();
          for (const g of own) {
            if ((g.s > 1 ? 1 : 0) !== near) continue;
            const speed = (620 + 420 * g.s) * size;
            g.y += speed * passed; g.x += speed * slant * passed; this.wrap(g, w, h);
            const long = (15 + 17 * g.s) * size; pen.moveTo(g.x, g.y); pen.lineTo(g.x - long * slant, g.y - long);
          }
          pen.stroke();
        }
      } else if (kind === 'dust') {
        pen.globalAlpha = 0.6;
        for (const near of [0, 1]) {
          pen.lineWidth = (near ? 4 : 2.2) * size; pen.beginPath();
          for (const g of own) {
            if ((g.s > 1 ? 1 : 0) !== near) continue;
            const speed = (240 + 620 * wind * g.s) * size;
            g.x += speed * passed; g.turn += passed * 2; g.y += Math.sin(g.turn) * 14 * passed; this.wrap(g, w, h);
            const long = (34 + 70 * g.s) * size; pen.moveTo(g.x, g.y); pen.quadraticCurveTo(g.x - long / 2, g.y + Math.sin(g.turn) * 7, g.x - long, g.y);
          }
          pen.stroke();
        }
      } else {
        const light = kind === 'pollen';
        pen.globalAlpha = light ? 0.85 : 0.95;
        for (const g of own) {
          g.turn += passed * (light ? 0.7 : 1.4);
          g.y += (light ? -9 + 14 * Math.sin(g.turn) : 46 + 60 * g.s) * size * passed; g.x += (Math.sin(g.turn) * 20 + wind * (light ? 40 : 210) * g.s) * size * passed; this.wrap(g, w, h);
          const r = (light ? 2.2 : 3) * g.s * size;
          if (party) { pen.save(); pen.translate(g.x, g.y); pen.rotate(g.turn); pen.fillRect(-r * 1.6, -r * 0.8, r * 3.2, r * 1.6); pen.restore(); }
          else { pen.beginPath(); pen.arc(g.x, g.y, r, 0, 6.3); pen.fill(); }
        }
      }
    }
    pen.globalAlpha = 1;
    // lightning: soft, and never more often than every four seconds
    if (now.bolt > 0.25 && passed) {
      this.nextFlash -= passed;
      if (this.nextFlash <= 0) { this.flash = 1; this.nextFlash = 4 + Math.random() * 7 / now.bolt; }
    }
    // set on the two things that flash, never as a variable of the stage: that would make the browser work out the whole drawing anew in every frame
    const flash = passed ? Math.max(0, this.flash - passed * 1.8) : 0;
    if (flash !== this.flash || this.bolts[0] !== this.querySelector('.sk-bolt')) {
      this.flash = flash; this.bolts = [...this.querySelectorAll<SVGElement>('.sk-bolt')];
      for (const bolt of this.bolts) bolt.style.opacity = flash.toFixed(2);
      this.glare.style.opacity = (flash * 0.22).toFixed(2);
    }
  }

  private wrap(g: Grain, w: number, h: number) {
    if (g.y > h + 60) { g.y = -20; g.x = Math.random() * (w + 200) - 20; } else if (g.y < -60) g.y = h + 10;
    if (g.x > w + 140) g.x = -20; else if (g.x < -140) g.x = w + 20;
  }
}

if (!customElements.get('sky-stage')) customElements.define('sky-stage', SkyStage);
