// Director: del scroll a la lámina.  Cada elemento con data-shot es un plano:
// qué lámina, con qué encuadre (foco y zoom de entrada → salida, el «Ken
// Burns»), cuánto se oscurece y en qué dirección entra el pincel.  Entre un
// plano y el siguiente hay un tramo de transición atado al scroll: subir y
// bajar la página pinta y despinta la lámina.

const DIRS = { right: [1, 0], left: [-1, 0], up: [0, -1], down: [0, 1] };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);
const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

// Encuadre dirigido: la caja de cada lámina (fracciones de la imagen) que la cámara nunca saca de pantalla,
// descontando la cabecera: tiendas, figuras, banderas, la cumbre. Un plano puede declarar la suya con data-foco
// («u0,v0,u1,v1», o «no» para dejarlo libre) cuando mira a algo concreto. En vertical, la lámina apaisada no se
// recorta a ciegas: la cámara la recorre en horizontal por la caja a lo largo del plano.
const FOCO = {
  fairy:  [0.15, 0.06, 0.92, 0.42],
  rupal:  [0.12, 0.02, 0.92, 0.88],
  diamir: [0.08, 0.05, 0.95, 0.9],
  camp1:  [0.1, 0.05, 0.75, 0.95],
  camp2:  [0.04, 0.25, 0.98, 0.96],
  camp3:  [0.2, 0.3, 0.8, 0.92],
  summit: [0, 0.3, 0.6, 0.96],
};

export class Director {
  constructor(stage, { reduced = false } = {}) {
    this.stage = stage;
    this.reduced = reduced;
    this.shots = [];
    this.listeners = [];
    this.shift = [0, 0];
    this.shiftTarget = [0, 0];
    this.current = null;
    this.collect();
    if (!reduced && matchMedia('(pointer: fine)').matches) {
      window.addEventListener('pointermove', (e) => {
        this.shiftTarget = [(e.clientX / window.innerWidth - 0.5) * 0.018, (e.clientY / window.innerHeight - 0.5) * 0.012];
      }, { passive: true });
    }
  }

  collect() {
    this.shots = [...document.querySelectorAll('[data-shot]')].map((el, i) => {
      const d = el.dataset;
      const [z0, z1] = (d.zoom || '1,1.06').split(',').map(Number);
      const [fx, fy] = (d.focus || '0.5,0.5').split(',').map(Number);
      const foco = d.foco === 'no' ? null : d.foco ? d.foco.split(',').map(Number) : FOCO[d.shot] || null;
      return {
        foco,
        i, el, id: d.shot, z0, z1: this.reduced ? z0 : (z1 ?? z0), fx, fy,
        dim: Number(d.dim || 0), dir: DIRS[d.dir] || DIRS.right,
        labels: d.labels || null, route: d.route || null, cam: d.cam || null,
        camp: d.camp || null, start: 0, len: 1, end: 1,
      };
    });
    this.measure();
  }

  measure() {
    const vh = window.innerHeight;
    const y0 = window.scrollY;
    for (const s of this.shots) s.top = s.el.getBoundingClientRect().top + y0;
    const docEnd = document.documentElement.scrollHeight - vh;
    this.shots.forEach((s, i) => {
      s.start = i === 0 ? 0 : s.top - vh * 0.62;
    });
    this.shots.forEach((s, i) => {
      const next = this.shots[i + 1];
      s.end = next ? next.start : Math.max(docEnd, s.start + 1);
      s.len = i === 0 ? 0 : Math.max(1, Math.min(vh * 0.72, (s.end - s.start) * 0.62));
    });
    this.portrait = window.innerWidth / window.innerHeight < 1.5;
    this.vertical = window.innerWidth / window.innerHeight < 0.8;
    const cab = document.querySelector('.cabecera');
    this.mg = [(cab ? cab.offsetHeight : 68) + (this.vertical ? 12 : 24), 16, 16, 16];
  }

  /** el encuadre {fx, fy, zoom} ajustado para que la caja f quede dentro, descontando los márgenes */
  encuadrar(id, fr, f) {
    const [iw, ih] = this.stage.size(id);
    const W = this.stage.cssW || window.innerWidth, H = this.stage.cssH || window.innerHeight;
    const rs = W / H, ri = iw / ih, mg = this.mg;
    const s1x = rs > ri ? 1 : rs / ri, s1y = rs > ri ? ri / rs : 1;
    const fu = Math.max(0.35, 1 - (mg[1] + mg[3]) / W), fv = Math.max(0.35, 1 - (mg[0] + mg[2]) / H);
    const zoom = Math.min(fr.zoom, Math.max(1, Math.min(s1x * fu / Math.max(f[2] - f[0], 1e-3), s1y * fv / Math.max(f[3] - f[1], 1e-3))));
    const sx = s1x / zoom, sy = s1y / zoom;
    const eje = (o, s2, a, b, mA, mB) => { const lo = b + mB - s2, hi = a - mA; return lo <= hi ? clamp(o, lo, hi) : clamp(o, hi, lo); };
    return {
      id, zoom,
      fx: eje(fr.fx - sx / 2, sx, f[0], f[2], mg[3] / W * sx, mg[1] / W * sx) + sx / 2,
      fy: eje(fr.fy - sy / 2, sy, f[1], f[3], mg[0] / H * sy, mg[2] / H * sy) + sy / 2,
    };
  }

  frame(s, k) {
    let zoom = lerp(s.z0, s.z1, easeInOut(clamp(k)));
    if (s.i === 0 && this.portrait) zoom *= 1.12;          // igual que las capas de la portada
    const fr = { id: s.id, fx: s.fx, fy: s.fy, zoom };
    if (s.route && this.seguir) return this.seguir(s, k, fr);     // la ruta: la cámara sigue al trazo
    const f = s.foco;
    if (!f || !this.stage.size(s.id)) return fr;
    if (this.vertical) {
      const [iw, ih] = this.stage.size(s.id);
      const sx = (this.stage.cssW / this.stage.cssH) / (iw / ih) / zoom;
      const p = this.reduced ? 0.5 : easeInOut(clamp(k));
      fr.fx = f[2] - f[0] > sx ? lerp(f[0] + sx / 2, f[2] - sx / 2, p) : (f[0] + f[2]) / 2;
      return this.encuadrar(s.id, fr, [fr.fx - 0.001, f[1], fr.fx + 0.001, f[3]]);
    }
    return this.encuadrar(s.id, fr, f);
  }

  onChange(fn) { this.listeners.push(fn); }

  update(y) {
    const shots = this.shots;
    if (!shots.length) return;
    let i = 0;
    for (let j = 0; j < shots.length; j++) if (shots[j].start <= y) i = j;
    const cur = shots[i];
    const prev = shots[i - 1];
    const t = cur.len ? clamp((y - cur.start) / cur.len) : 1;
    const k = clamp((y - cur.start) / (cur.end - cur.start));

    // movimiento suave del ratón (parallax de la lámina)
    this.shift[0] = lerp(this.shift[0], this.shiftTarget[0], 0.06);
    this.shift[1] = lerp(this.shift[1], this.shiftTarget[1], 0.06);
    const moving = Math.abs(this.shift[0] - this.shiftTarget[0]) + Math.abs(this.shift[1] - this.shiftTarget[1]) > 1e-4;

    let state;
    const B = this.frame(cur, k);
    if (!prev || t >= 1) {
      state = { a: B, b: null, p: 0, dir: cur.dir, dim: cur.dim };
    } else {
      const A = this.frame(prev, 1);
      if (prev.id === cur.id) {
        // misma lámina: solo cambia el encuadre
        const e = easeInOut(t);
        state = { a: { id: cur.id, fx: lerp(A.fx, B.fx, e), fy: lerp(A.fy, B.fy, e), zoom: lerp(A.zoom, B.zoom, e) }, b: null, p: 0, dir: cur.dir, dim: lerp(prev.dim, cur.dim, e) };
      } else {
        // si la de destino aún no está, esperar con la de origen
        if (!this.stage.isReady(cur.id)) this.stage.load(cur.id);
        state = { a: A, b: B, p: t, dir: cur.dir, dim: lerp(prev.dim, cur.dim, ease(t)), seed: i * 1.37 };
      }
    }
    state.shift = this.shift.slice();
    const key = JSON.stringify([state.a, state.b, state.p.toFixed(4), state.dim.toFixed(3), state.shift[0].toFixed(5), state.shift[1].toFixed(5)]);
    if (key !== this._key || moving) {
      this._key = key;
      this.stage.set(state);
    }
    // anticipar la carga de la siguiente
    const nxt = shots[i + 1];
    if (nxt && !this.stage.isReady(nxt.id)) this.stage.load(nxt.id);

    const settled = !prev || t >= 1;
    const info = { shot: cur, prev, t, k, settled, frame: settled ? B : null, y, dominant: t > 0.5 || !prev ? cur : prev };
    this.current = cur;
    for (const fn of this.listeners) fn(info);         // cada oyente compara y solo toca el DOM si cambia algo
  }
}
