/* AutoCAN IDS : voiture en 3D animée pour l'écran d'accueil (composant Streamlit st.components.v2).
   Dessin en Canvas 2D, sans bibliothèque externe : l'animation marche aussi sans connexion internet.
   Illustration : des messages circulent sur le bus CAN ; un faux message entre par la prise OBD-II
   et AutoCAN IDS le repère. (L'outil réel analyse des enregistrements, hors ligne.)
   Le même code est utilisé dans la maquette Claude Design (planche « Animation 3D seule »).

   On peut tourner la voiture en la faisant glisser à la souris (ou au doigt, horizontalement) ;
   au survol, le nom des calculateurs s'affiche. Si l'ordinateur demande moins d'animations,
   l'image reste fixe (mais se tourne toujours à la souris).

   autocanScene(canvas, {theme: "dark" | "light", colors: {primary, red, text}, font})
     -> {setTheme(theme, colors), resize(), stop()} */
function autocanScene(canvas, opts) {
  opts = opts || {};
  const ctx = canvas.getContext("2d");
  const mq = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : null;
  const reduced = () => !!(mq && mq.matches);
  const FONT = opts.font || "Inter, system-ui, sans-serif";

  // ---------- outils ----------
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
  const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
  const rgba = (c, a) => "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + clamp(a, 0, 1).toFixed(3) + ")";
  function hexToRgb(h) {
    if (!h) return null;
    h = String(h).trim();
    let m = /^#([0-9a-f]{6})$/i.exec(h);
    if (m) { const n = parseInt(m[1], 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
    m = /^#([0-9a-f]{3})$/i.exec(h);
    if (m) return [0, 1, 2].map((i) => parseInt(m[1][i] + m[1][i], 16));
    m = /^rgba?\(([^)]+)\)$/i.exec(h);
    if (m) { const p = m[1].split(",").map(parseFloat); if (p.length >= 3) return p.slice(0, 3).map(Math.round); }
    return null;
  }
  // courbe lisse (Hermite) passant par des points [x, y] triés par x croissant
  function spline(pts) {
    const n = pts.length, xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    const m = ys.map((_, i) => i === 0 ? (ys[1] - ys[0]) / (xs[1] - xs[0])
      : i === n - 1 ? (ys[n - 1] - ys[n - 2]) / (xs[n - 1] - xs[n - 2])
      : (ys[i + 1] - ys[i - 1]) / (xs[i + 1] - xs[i - 1]));
    return (x) => {
      if (x <= xs[0]) return ys[0];
      if (x >= xs[n - 1]) return ys[n - 1];
      let i = 1;
      while (x > xs[i]) i++;
      const h = xs[i] - xs[i - 1], t = (x - xs[i - 1]) / h, t2 = t * t, t3 = t2 * t;
      return (2 * t3 - 3 * t2 + 1) * ys[i - 1] + (t3 - 2 * t2 + t) * h * m[i - 1]
        + (-2 * t3 + 3 * t2) * ys[i] + (t3 - t2) * h * m[i];
    };
  }
  function prng(seed) {
    return function () {
      seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---------- couleurs ----------
  const BASE = {
    dark: {
      body: [20, 184, 166], hi: [94, 234, 212], node: [226, 232, 240], msg: [153, 246, 228],
      attack: [248, 113, 113], tail: [253, 186, 116], text: "#E2E8F0", soft: "#94A3B8",
      pill: "rgba(11,18,32,0.88)", pillLine: "rgba(148,163,184,0.35)", add: true,
      shadow: [0, 0, 0], shadowA: 0.5, glowA: 0.13,
      alpha: { body: 0.30, key: 0.78, ring: 0.16, wheel: 0.42, arch: 0.6, light: 0.95, tail: 0.75, bus: 0.9,
        stub: 0.5, node: 0.8, ground: 0.22, grid: 0.13, beam: 0.16, dust: 0.45 },
    },
    light: {
      body: [15, 118, 110], hi: [13, 148, 136], node: [15, 23, 42], msg: [13, 148, 136],
      attack: [220, 38, 38], tail: [217, 119, 6], text: "#0F172A", soft: "#475569",
      pill: "rgba(255,255,255,0.94)", pillLine: "rgba(100,116,139,0.45)", add: false,
      shadow: [15, 23, 42], shadowA: 0.10, glowA: 0.07,
      alpha: { body: 0.34, key: 0.85, ring: 0.18, wheel: 0.5, arch: 0.7, light: 0.95, tail: 0.8, bus: 0.95,
        stub: 0.6, node: 0.85, ground: 0.28, grid: 0.16, beam: 0.08, dust: 0.35 },
    },
  };
  let P = null;
  function applyTheme(theme, colors) {
    const dark = theme !== "light";
    P = Object.assign({}, BASE[dark ? "dark" : "light"]);
    if (colors) {
      const pr = hexToRgb(colors.primary), rd = hexToRgb(colors.red);
      if (pr) {
        P.body = pr;
        P.hi = dark ? mix(pr, [255, 255, 255], 0.35) : mix(pr, [0, 0, 0], 0.1);
        P.msg = dark ? mix(pr, [255, 255, 255], 0.55) : pr;
      }
      if (rd) P.attack = rd;
      if (colors.text) P.text = colors.text;
    }
  }
  applyTheme(opts.theme, opts.colors);

  // ---------- carrosserie (mètres ; x vers l'avant, y vers le haut) ----------
  const yTop = spline([[-2.25, 0.84], [-2.08, 0.96], [-1.75, 1.0], [-1.45, 1.13], [-0.95, 1.38], [-0.5, 1.45],
    [0.05, 1.45], [0.4, 1.38], [0.75, 1.13], [1.1, 0.93], [1.55, 0.86], [1.95, 0.78], [2.15, 0.68], [2.25, 0.56]]);
  const yBelt = spline([[-2.25, 0.8], [-2.05, 0.9], [-1.6, 0.94], [-0.6, 0.92], [0.4, 0.88], [1.1, 0.82],
    [1.8, 0.74], [2.1, 0.64], [2.25, 0.52]]);
  const yBot = spline([[-2.25, 0.38], [-2.05, 0.26], [-1.8, 0.21], [1.8, 0.21], [2.05, 0.25], [2.25, 0.36]]);
  const plan = (x) => Math.sqrt(Math.max(0, 1 - Math.pow(Math.abs(x) / 2.3, 8)));
  const WHEEL_X = [1.38, -1.38], WHEEL_Y = 0.33, WHEEL_R = 0.33, ARCH_R = 0.43;
  const inArch = (p) => Math.abs(p[2]) > 0.25 && WHEEL_X.some((wx) => (p[0] - wx) ** 2 + (p[1] - WHEEL_Y) ** 2 < ARCH_R * ARCH_R);
  function ring(x) {
    const hw = 0.9 * plan(x), yb = yBot(x), ybl = yBelt(x), yt = yTop(x);
    const cab = clamp((yt - ybl - 0.12) / 0.3, 0, 1);
    const thw = hw * (0.84 - 0.16 * cab), mid = yb + 0.55 * (ybl - yb);
    return [[x, yb, -0.78 * hw], [x, yb + 0.12, -hw], [x, mid, -1.02 * hw], [x, ybl, -0.99 * hw],
      [x, yt - 0.02, -thw], [x, yt + 0.02, 0], [x, yt - 0.02, thw], [x, ybl, 0.99 * hw],
      [x, mid, 1.02 * hw], [x, yb + 0.12, hw], [x, yb, 0.78 * hw]];
  }

  // styles de traits : les premiers (jusqu'à `tail`) forment la voiture
  const ST = { body: 0, key: 1, ring: 2, wheel: 3, arch: 4, light: 5, tail: 6, bus: 7, stub: 8, node: 9 };
  const PTS = [], SEG = [];
  const addPts = (pts) => pts.map((p) => { PTS.push(p); return PTS.length - 1; });
  function addLine(points, style, closed, noCut) {
    const idx = addPts(points);
    const n = points.length, last = closed ? n : n - 1;
    for (let i = 0; i < last; i++) {
      const a = idx[i], b = idx[(i + 1) % n];
      if (noCut || (!inArch(PTS[a]) && !inArch(PTS[b]))) SEG.push([a, b, style]);
    }
  }
  // lignes de la carrosserie dans le sens de la longueur
  const NX = 64, LON = [];
  for (let i = 0; i < NX; i++) LON.push(ring(-2.25 + (4.5 * i) / (NX - 1)));
  for (let k = 0; k < 11; k++) {
    addLine(LON.map((r) => r[k]), [3, 4, 6, 7].includes(k) ? ST.key : ST.body, false);
  }
  // sections transversales
  [-2.05, -1.72, -1.38, -1.02, -0.62, -0.2, 0.22, 0.62, 1.02, 1.38, 1.72, 2.05].forEach((x) => addLine(ring(x), ST.ring, true));
  // lignes des portières (de la vitre au bas de caisse)
  [0.58, -0.42].forEach((x) => {
    const r = ring(x);
    addLine([r[1], r[2], r[3]], ST.key, false);
    addLine([r[9], r[8], r[7]], ST.key, false);
  });
  // rétroviseurs
  [-1, 1].forEach((s) => {
    addLine([[0.86, 0.9, s * 0.9], [0.74, 0.98, s * 1.06], [0.66, 0.98, s * 1.08], [0.7, 0.9, s * 0.92]], ST.key, false, true);
  });
  // vitres (léger remplissage) : côtés, pare-brise et lunette arrière
  const GLASS = [];
  for (let i = 0; i < NX - 1; i++) {
    const r0 = LON[i], r1 = LON[i + 1], x = (r0[0][0] + r1[0][0]) / 2;
    if (clamp((yTop(x) - yBelt(x) - 0.12) / 0.3, 0, 1) < 0.25) continue;
    GLASS.push([r0[3], r1[3], r1[4], r0[4]], [r0[7], r1[7], r1[6], r0[6]]);
    if ((x > 0.42 && x < 1.08) || (x < -0.98 && x > -1.68)) {
      GLASS.push([r0[4], r1[4], r1[5], r0[5]], [r0[5], r1[5], r1[6], r0[6]]);
    }
  }
  // roues : pneu (2 faces), jante à 10 branches, moyeu ; passages de roue
  const circle = (cxw, cyw, z, r, n) => Array.from({ length: n }, (_, i) => {
    const a = (2 * Math.PI * i) / n; return [cxw + r * Math.cos(a), cyw + r * Math.sin(a), z];
  });
  WHEEL_X.forEach((wx) => [-1, 1].forEach((s) => {
    const outer = circle(wx, WHEEL_Y, s * 0.84, WHEEL_R, 28), inner = circle(wx, WHEEL_Y, s * 0.64, WHEEL_R, 28);
    [outer, inner, circle(wx, WHEEL_Y, s * 0.85, 0.235, 24), circle(wx, WHEEL_Y, s * 0.85, 0.06, 10)]
      .forEach((c) => addLine(c, ST.wheel, true, true));
    for (let i = 0; i < 8; i++) addLine([outer[i * 3.5 | 0], inner[i * 3.5 | 0]], ST.wheel, false, true);
    for (let i = 0; i < 10; i++) {
      const a = (2 * Math.PI * i) / 10 + 0.3, b = a + (i % 2 ? -0.12 : 0.12);
      addLine([[wx + 0.06 * Math.cos(a), WHEEL_Y + 0.06 * Math.sin(a), s * 0.85],
        [wx + 0.235 * Math.cos(b), WHEEL_Y + 0.235 * Math.sin(b), s * 0.85]], ST.wheel, false, true);
    }
    addLine(Array.from({ length: 17 }, (_, i) => {
      const a = (Math.PI * i) / 16; return [wx + ARCH_R * Math.cos(a), WHEEL_Y + ARCH_R * Math.sin(a), s * 0.9];
    }), ST.arch, false, true);
  }));
  // feux : phares, bandeau lumineux avant (style voiture électrique), bandeau arrière
  [-1, 1].forEach((s) => {
    addLine([[2.16, 0.665, s * 0.4], [2.03, 0.705, s * 0.72]], ST.light, false, true);
    addLine([[2.18, 0.625, s * 0.38], [2.05, 0.66, s * 0.7]], ST.light, false, true);
  });
  addLine(Array.from({ length: 13 }, (_, i) => {
    const z = -0.62 + (1.24 * i) / 12; return [2.235 - 0.09 * (z / 0.62) ** 2, 0.585, z];
  }), ST.light, false, true);
  addLine(Array.from({ length: 15 }, (_, i) => {
    const z = -0.76 + (1.52 * i) / 14; return [-2.215 + 0.08 * (z / 0.76) ** 2, 0.865, z];
  }), ST.tail, false, true);
  const CAR_STYLES = ST.tail;  // styles 0..6 : la voiture (révélée par l'intro, touchée par l'onde)

  // ---------- réseau CAN ----------
  const BUS_Y = 0.3, BUS_X0 = 1.95, BUS_X1 = -1.95, IDS_X = 0.12, IDS_C = [IDS_X, BUS_Y, 0];
  const NODES = [
    { label: "Moteur", p: [1.7, 0.62, 0.3] },
    { label: "Freins (ABS)", p: [1.42, 0.52, -0.5] },
    { label: "Direction", p: [1.02, 0.8, -0.4] },
    { label: "Tableau de bord", p: [0.9, 0.95, 0.08] },
    { label: "Boîte de vitesses", p: [0.5, 0.44, 0.22] },
    { label: "Prise OBD-II", p: [0.8, 0.52, -0.62], obd: true },
    { label: "Carrosserie", p: [-0.4, 0.56, 0.52] },
    { label: "Télématique", p: [-1.35, 1.1, 0.0] },
  ];
  // paire torsadée (CAN-H / CAN-L)
  [0, Math.PI].forEach((ph) => {
    const n = 180, k = (2 * Math.PI) / 0.22;
    addLine(Array.from({ length: n }, (_, i) => {
      const x = BUS_X0 + ((BUS_X1 - BUS_X0) * i) / (n - 1);
      return [x, BUS_Y + 0.022 * Math.cos(k * x + ph), 0.022 * Math.sin(k * x + ph)];
    }), ST.bus, false, true);
  });
  const stubPath = (n) => {
    const [x, , z] = n.p;
    return Math.abs(z) > 0.05 ? [n.p, [x, BUS_Y, z], [x, BUS_Y, 0]] : [n.p, [x, BUS_Y, 0]];
  };
  NODES.forEach((n) => {
    addLine(stubPath(n), ST.stub, false, true);
    const s = 0.065, [x, y, z] = n.p;
    const c = [-1, 1].flatMap((a) => [-1, 1].flatMap((b) => [-1, 1].map((d) => [x + a * s, y + b * s, z + d * s])));
    const idx = addPts(c);
    [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]
      .forEach(([a, b]) => SEG.push([idx[a], idx[b], ST.node]));
  });
  // milieu de chaque trait (intro, ligne de balayage, onde d'alerte)
  const MID = SEG.map(([a, b]) => [(PTS[a][0] + PTS[b][0]) / 2, (PTS[a][1] + PTS[b][1]) / 2, (PTS[a][2] + PTS[b][2]) / 2]);
  const DIST_IDS = MID.map((m) => Math.hypot(m[0] - IDS_C[0], m[1] - IDS_C[1], m[2] - IDS_C[2]));

  function makePath(pts) {
    const cum = [0];
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i];
      cum.push(cum[i - 1] + Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]));
    }
    return { pts, cum, len: cum[cum.length - 1] };
  }
  function pointAt(path, s) {
    s = clamp(s, 0, path.len);
    let i = 1;
    while (i < path.cum.length - 1 && path.cum[i] < s) i++;
    const a = path.pts[i - 1], b = path.pts[i], seg = path.cum[i] - path.cum[i - 1] || 1, t = (s - path.cum[i - 1]) / seg;
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  }
  const NORMAL = NODES.filter((n) => !n.obd), OBD = NODES.find((n) => n.obd);
  const routeBetween = (a, b) => makePath(stubPath(a).concat(stubPath(b).reverse()));
  const ATTACK_PATH = makePath(stubPath(OBD).concat([IDS_C]));
  const ATTACKS = [
    { name: "Attaque DoS repérée", by: "par la forêt aléatoire", burst: 3 },
    { name: "Attaque Fuzzy repérée", by: "par la forêt aléatoire", burst: 2 },
    { name: "Attaque Gear repérée", by: "par la forêt aléatoire", burst: 1 },
    { name: "Attaque RPM repérée", by: "par la forêt aléatoire", burst: 1 },
    { name: "Anomalie inconnue repérée", by: "par le détecteur d'anomalies (LOF)", burst: 1 },
  ];
  const CYCLE = 8, T_PLUG = 0.7, ATTACK_SPEED = 0.85, INTRO = 1.8;
  const T_CAUGHT = T_PLUG + ATTACK_PATH.len / ATTACK_SPEED;

  // ---------- décor : sol quadrillé, poussières ----------
  const GRID = [[], [], []];  // trois niveaux d'opacité selon la distance au centre
  for (let v = -6.4; v <= 6.41; v += 0.8) {
    for (let u = -6.4; u < 6.39; u += 0.8) {
      [[[u, 0, v], [u + 0.8, 0, v]], [[v, 0, u], [v, 0, u + 0.8]]].forEach(([p, q]) => {
        const r = Math.hypot((p[0] + q[0]) / 2, (p[2] + q[2]) / 2);
        if (r > 6.2 || r < 1.2) return;
        GRID[r < 3.4 ? 0 : r < 4.9 ? 1 : 2].push(p, q);
      });
    }
  }
  const rd0 = prng(3);
  const DUST = Array.from({ length: 46 }, () => ({
    x: (rd0() - 0.5) * 10, y: 0.2 + rd0() * 3, z: (rd0() - 0.5) * 10, v: 0.04 + rd0() * 0.1, s: 0.6 + rd0() * 1.1,
  }));

  // ---------- caméra ----------
  const DIST = 8.6, PITCH = 0.38, TY = 0.55, NEAR = DIST - 2.8, FAR = DIST + 2.8;
  let W = 0, H = 0, DPR = 1, focal = 1, focalEff = 1, cx = 0, cy = 0;
  let yaw = 0.62, yawVel = 0, cosY = 1, sinY = 0;
  const cosP = Math.cos(PITCH), sinP = Math.sin(PITCH);
  function proj(p) {
    const x1 = p[0] * cosY + p[2] * sinY, z1 = -p[0] * sinY + p[2] * cosY, y1 = p[1] - TY;
    const y2 = y1 * cosP + z1 * sinP, z2 = -y1 * sinP + z1 * cosP, d = Math.max(0.5, DIST + z2), f = focalEff / d;
    return [cx + x1 * f, cy - y2 * f, d, f];
  }
  const depthFade = (d) => 1 - 0.62 * clamp((d - NEAR) / (FAR - NEAR), 0, 1);

  // ---------- souris : glisser pour tourner, survol pour lire les noms ----------
  const ptr = { x: 0, y: 0, inside: false, drag: false, lastX: 0, lastT: 0 };
  canvas.style.cursor = "grab";
  canvas.style.touchAction = "pan-y";
  function posOf(e) { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }
  const onDown = (e) => {
    [ptr.x, ptr.y] = posOf(e);
    ptr.drag = true; ptr.lastX = ptr.x; ptr.lastT = performance.now(); yawVel = 0;
    canvas.style.cursor = "grabbing";
    if (canvas.setPointerCapture) canvas.setPointerCapture(e.pointerId);
  };
  const onMove = (e) => {
    [ptr.x, ptr.y] = posOf(e);
    ptr.inside = true;
    if (!ptr.drag) { if (reduced()) drawStill(); return; }
    const now = performance.now(), dx = ptr.x - ptr.lastX, dtm = Math.max(0.008, (now - ptr.lastT) / 1000);
    yaw += dx * 0.009;
    yawVel = clamp((dx * 0.009) / dtm, -4, 4);
    ptr.lastX = ptr.x; ptr.lastT = now;
    if (reduced()) drawStill();
  };
  const onUp = () => { ptr.drag = false; canvas.style.cursor = "grab"; if (reduced()) yawVel = 0; };
  const onLeave = () => { ptr.inside = false; if (reduced()) drawStill(); };
  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onUp);
  canvas.addEventListener("pointercancel", onUp);
  canvas.addEventListener("pointerleave", onLeave);

  // ---------- messages normaux ----------
  let msgs = [], spawnIn = 0, okFlash = 0, rand = prng(7);
  function spawn(sim) {
    const a = NORMAL[(rand() * NORMAL.length) | 0];
    let b = NORMAL[(rand() * NORMAL.length) | 0];
    if (b === a) b = NORMAL[(NORMAL.indexOf(a) + 1) % NORMAL.length];
    const path = routeBetween(a, b);
    msgs.push({ path, s: sim ? rand() * path.len : 0, v: 1.3 + rand() * 0.6, lastX: null });
  }
  function seedStatic() {
    rand = prng(11); msgs = [];
    for (let i = 0; i < 12; i++) spawn(true);
  }

  // ---------- dessin ----------
  function strokeSegments(proj2, style, color, alpha, width, minX) {
    const buckets = [[], [], [], []];
    for (let i = 0; i < SEG.length; i++) {
      const [a, b, st] = SEG[i];
      if (st !== style || MID[i][0] < minX) continue;
      const d = (proj2[a][2] + proj2[b][2]) / 2;
      buckets[clamp(((d - NEAR) / (FAR - NEAR)) * 4 | 0, 0, 3)].push(a, b);
    }
    ctx.lineWidth = width;
    for (let k = 3; k >= 0; k--) {
      const list = buckets[k];
      if (!list.length) continue;
      ctx.strokeStyle = rgba(color, alpha * [1, 0.8, 0.6, 0.42][k]);
      ctx.beginPath();
      for (let i = 0; i < list.length; i += 2) {
        const p = proj2[list[i]], q = proj2[list[i + 1]];
        ctx.moveTo(p[0], p[1]);
        ctx.lineTo(q[0], q[1]);
      }
      ctx.stroke();
    }
  }
  // traits de la voiture choisis par une condition sur leur milieu (balayage, onde d'alerte)
  function strokeWhere(proj2, test, color, alpha, width) {
    ctx.lineWidth = width;
    ctx.strokeStyle = rgba(color, alpha);
    ctx.beginPath();
    for (let i = 0; i < SEG.length; i++) {
      const [a, b, st] = SEG[i];
      if (st > CAR_STYLES || !test(i)) continue;
      ctx.moveTo(proj2[a][0], proj2[a][1]);
      ctx.lineTo(proj2[b][0], proj2[b][1]);
    }
    ctx.stroke();
  }
  function dot(p, r, c, a, halo) {
    if (halo) {
      ctx.fillStyle = rgba(c, a * (P.add ? 0.22 : 0.1));
      ctx.beginPath(); ctx.arc(p[0], p[1], r * halo, 0, 2 * Math.PI); ctx.fill();
    }
    ctx.fillStyle = rgba(c, a);
    ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 2 * Math.PI); ctx.fill();
  }
  function background() {
    // halo doux derrière la voiture
    const c0 = proj([0, 0.6, 0]), R = 0.62 * Math.min(W, H * 1.6);
    const g = ctx.createRadialGradient(c0[0], c0[1], 0, c0[0], c0[1], R);
    g.addColorStop(0, rgba(P.body, P.glowA));
    g.addColorStop(1, rgba(P.body, 0));
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
    // sol quadrillé qui s'efface au loin
    ctx.lineWidth = 1;
    GRID.forEach((list, k) => {
      ctx.strokeStyle = rgba(P.body, P.alpha.grid * [1, 0.55, 0.25][k]);
      ctx.beginPath();
      for (let i = 0; i < list.length; i += 2) {
        const p = proj(list[i]), q = proj(list[i + 1]);
        ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]);
      }
      ctx.stroke();
    });
  }
  function ground(t, alert) {
    // ombre douce sous la voiture
    const c0 = proj([0, 0, 0]);
    const g = ctx.createRadialGradient(c0[0], c0[1], 0, c0[0], c0[1], 2.6 * c0[3]);
    g.addColorStop(0, rgba(P.shadow, P.shadowA));
    g.addColorStop(1, rgba(P.shadow, 0));
    ctx.fillStyle = g;
    ctx.beginPath();
    for (let i = 0; i <= 48; i++) {
      const a = (2 * Math.PI * i) / 48, q = proj([2.6 * Math.cos(a), 0, 1.35 * Math.sin(a)]);
      i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]);
    }
    ctx.fill();
    // plateau tournant : cercles et graduations
    const ring3 = (r, a0, a1, n) => {
      ctx.beginPath();
      for (let i = 0; i <= n; i++) {
        const a = a0 + ((a1 - a0) * i) / n, q = proj([r * Math.cos(a), 0, r * Math.sin(a)]);
        i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]);
      }
      ctx.stroke();
    };
    ctx.lineWidth = 1;
    ctx.strokeStyle = rgba(P.body, P.alpha.ground * 0.7);
    ring3(2.6, 0, 2 * Math.PI, 72);
    ring3(3.2, 0, 2 * Math.PI, 72);
    ctx.strokeStyle = rgba(P.body, P.alpha.ground);
    ring3(2.9, 0, 2 * Math.PI, 90);
    ctx.beginPath();
    for (let i = 0; i < 60; i++) {
      const a = (2 * Math.PI * i) / 60, r1 = 2.9, r2 = i % 5 ? 2.97 : 3.04;
      const p = proj([r1 * Math.cos(a), 0, r1 * Math.sin(a)]), q = proj([r2 * Math.cos(a), 0, r2 * Math.sin(a)]);
      ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]);
    }
    ctx.stroke();
    // arc de balayage
    const sa = t * 0.9;
    ctx.lineWidth = 2;
    ctx.strokeStyle = rgba(alert > 0 ? P.attack : P.hi, 0.35 + 0.45 * Math.max(alert, 0.4));
    ring3(2.9, sa, sa + 0.7, 24);
    if (alert > 0) {
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = rgba(P.attack, 0.5 * alert);
      ring3(3.2, 0, 2 * Math.PI, 72);
    }
  }
  function beams(a) {
    // faisceaux des phares sur le sol, devant la voiture
    [-1, 1].forEach((s) => {
      const quad = [[2.15, 0.01, s * 0.38], [2.15, 0.01, s * 0.74], [3.7, 0.01, s * 1.25], [3.7, 0.01, s * 0.15]].map(proj);
      // faisceaux seulement quand la voiture est vue de côté (sinon ils viennent vers la caméra)
      if (quad[2][2] < quad[0][2] - 0.6 || quad.some((q) => q[2] < 3 || q[1] > H * 0.97)) return;
      const p0 = proj([2.2, 0, s * 0.56]), p1 = proj([3.7, 0, s * 0.7]);
      const g = ctx.createLinearGradient(p0[0], p0[1], p1[0], p1[1]);
      g.addColorStop(0, rgba(P.hi, P.alpha.beam * a));
      g.addColorStop(1, rgba(P.hi, 0));
      ctx.fillStyle = g;
      ctx.beginPath();
      quad.forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])));
      ctx.closePath();
      ctx.fill();
    });
  }
  function pill(x, y, line1, line2, color) {
    ctx.font = "600 13px " + FONT;
    const w1 = ctx.measureText(line1).width;
    ctx.font = "400 11px " + FONT;
    const w2 = line2 ? ctx.measureText(line2).width : 0;
    const w = Math.max(w1, w2) + 24, h = line2 ? 42 : 26;
    x = clamp(x, 6, W - w - 6); y = clamp(y, 6, H - h - 6);
    ctx.fillStyle = P.pill;
    ctx.strokeStyle = P.pillLine;
    ctx.lineWidth = 1;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, 8); else ctx.rect(x, y, w, h);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = rgba(color, 1);
    ctx.beginPath(); ctx.arc(x + 12, y + 13, 3.5, 0, 2 * Math.PI); ctx.fill();
    ctx.fillStyle = P.text;
    ctx.font = "600 13px " + FONT;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    ctx.fillText(line1, x + 21, y + 13.5);
    if (line2) {
      ctx.fillStyle = P.soft;
      ctx.font = "400 11px " + FONT;
      ctx.fillText(line2, x + 12, y + 30);
    }
  }
  function label(p, text, color, dx, dy, weight) {
    ctx.font = (weight || 500) + " 11px " + FONT;
    ctx.textBaseline = "middle";
    ctx.fillStyle = color;
    ctx.fillText(text, p[0] + dx, p[1] + dy);
  }
  // bande « fenêtres de 100 ms » en haut à gauche : chaque case est une fenêtre analysée
  function windowStrip(t) {
    const largeur = Math.min(250, W * 0.42), x0 = 16, y0 = 30, pas = 8, n = Math.floor(largeur / pas);
    ctx.textAlign = "left";
    label([x0, 18], "Analyse par fenêtres de 100 ms", P.soft, 0, 0);
    const pos = t / 0.1, wNow = Math.floor(pos), frac = pos - wNow;
    ctx.save();
    ctx.beginPath(); ctx.rect(x0, y0 - 1, n * pas, 12); ctx.clip();
    let alerteX = null;
    for (let i = -1; i < n; i++) {
      const w = wNow - i, phase = ((w * 0.1) % CYCLE + CYCLE) % CYCLE;
      const enAlerte = phase >= T_CAUGHT - 0.25 && phase <= T_CAUGHT + 1.1;
      const x = x0 + (n - 1 - i) * pas - frac * pas;
      ctx.fillStyle = enAlerte ? rgba(P.attack, 0.9) : rgba(P.body, i === 0 ? 0.75 : 0.28);
      ctx.fillRect(x, y0, pas - 2, 10);
      if (enAlerte) alerteX = alerteX === null ? x : Math.min(alerteX, x);
    }
    ctx.restore();
    if (alerteX !== null && alerteX < x0 + n * pas - 4) label([Math.max(alerteX, x0), y0 + 20], "alerte", rgba(P.attack, 1), 0, 0, 600);
  }

  function frame(t, dt, still) {
    if (!W || !H) return;
    // rotation : automatique (plus lente au survol et pendant l'alerte), plus l'élan donné à la souris
    const cycle = Math.floor(t / CYCLE), phase = t - cycle * CYCLE;
    const attack = ATTACKS[((cycle % ATTACKS.length) + ATTACKS.length) % ATTACKS.length];
    const sinceCaught = phase - T_CAUGHT;
    const alert = sinceCaught >= 0 && sinceCaught < 2.2 ? 1 - sinceCaught / 2.2 : 0;
    if (!still && !ptr.drag) {
      const auto = 0.16 * (ptr.inside ? 0.35 : 1) * (alert > 0 ? 0.45 : 1);
      yaw += (auto + yawVel) * dt;
      yawVel *= Math.exp(-dt * 2.2);
    }
    cosY = Math.cos(yaw); sinY = Math.sin(yaw);
    // léger rapprochement de la caméra quand l'attaque est repérée
    const zoom = still ? 0 : smooth(sinceCaught / 0.5) * (1 - smooth((sinceCaught - 1.6) / 0.8));
    focalEff = focal * (1 + 0.07 * (sinceCaught >= 0 ? zoom : 0));
    const intro = still ? 1 : smooth(t / INTRO), revealX = intro < 1 ? 2.6 - intro * 5.3 : -99;

    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.globalCompositeOperation = "source-over";
    background();
    ground(still ? 1.2 : t, alert);

    const proj2 = PTS.map(proj);
    ctx.globalCompositeOperation = P.add ? "lighter" : "source-over";
    ctx.lineCap = "round";
    beams(intro);
    // poussières qui montent doucement
    DUST.forEach((d) => {
      if (!still) { d.y += d.v * dt; if (d.y > 3.3) d.y = 0.2; }
      const q = proj([d.x, d.y, d.z]);
      if (q[2] < 2) return;
      ctx.fillStyle = rgba(P.msg, P.alpha.dust * depthFade(q[2]) * Math.min(1, (3.3 - d.y) * 1.5));
      ctx.fillRect(q[0], q[1], d.s, d.s);
    });
    const A = P.alpha;
    // vitres
    ctx.fillStyle = rgba(P.body, (P.add ? 0.07 : 0.06) * intro);
    ctx.beginPath();
    GLASS.forEach((quad) => {
      if (quad[0][0] < revealX) return;
      quad.forEach((p, i) => { const q = proj(p); i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); });
      ctx.closePath();
    });
    ctx.fill();
    strokeSegments(proj2, ST.ring, P.body, A.ring, 1, revealX);
    strokeSegments(proj2, ST.body, P.body, A.body, 1, revealX);
    strokeSegments(proj2, ST.key, P.hi, A.key, 1.4, revealX);
    // ligne de balayage : à l'intro elle « dessine » la voiture, ensuite elle passe toutes les 6 s
    const scanX = intro < 1 ? revealX : (still ? 99 : 2.5 - ((t % 6) / 2.4) * 5);
    if (Math.abs(scanX) < 2.6) strokeWhere(proj2, (i) => Math.abs(MID[i][0] - scanX) < 0.09, P.hi, P.add ? 0.95 : 0.8, 1.7);
    strokeSegments(proj2, ST.wheel, P.body, A.wheel, 1, revealX);
    strokeSegments(proj2, ST.arch, P.hi, A.arch, 1.4, revealX);
    strokeSegments(proj2, ST.light, P.hi, A.light, 2.4, revealX);
    strokeSegments(proj2, ST.tail, P.tail, A.tail, 2.2, revealX);
    // onde d'alerte : un anneau rouge parcourt la carrosserie depuis AutoCAN IDS
    if (!still && sinceCaught >= 0 && sinceCaught < 1.3) {
      const rw = 0.3 + sinceCaught * 3.2;
      strokeWhere(proj2, (i) => Math.abs(DIST_IDS[i] - rw) < 0.12, P.attack,
        (P.add ? 0.85 : 0.5) * (1 - sinceCaught / 1.3), 1.6);
    }
    const net = still ? 1 : smooth((t - INTRO * 0.6) / 0.8);  // le réseau apparaît après la carrosserie
    if (net <= 0) return;
    ctx.globalAlpha = net;
    strokeSegments(proj2, ST.stub, P.hi, A.stub, 1.1, -99);
    strokeSegments(proj2, ST.bus, P.hi, A.bus, 1.3, -99);
    strokeSegments(proj2, ST.node, P.node, A.node, 1, -99);

    // calculateurs : point lumineux au centre ; la prise OBD-II clignote quand l'attaque arrive
    const nodesProj = NODES.map((n) => {
      const q = proj(n.p), fade = depthFade(q[2]);
      let c = P.hi, a = 0.85 * fade;
      if (n.obd) {
        c = P.attack;
        const plug = phase < T_PLUG + 0.6 ? 0.5 + 0.5 * Math.sin(phase * 18) : 0.35;
        a = (0.45 + 0.55 * plug) * fade;
      }
      dot(q, 3.2 * q[3] / 90, c, a, 3);
      return q;
    });

    // messages normaux, avec une petite traînée
    if (!still) {
      spawnIn -= dt;
      while (spawnIn <= 0) { spawn(false); spawnIn += 0.16 + rand() * 0.12; }
    }
    msgs = msgs.filter((m) => m.s < m.path.len);
    msgs.forEach((m) => {
      if (!still) m.s += m.v * dt;
      const w = pointAt(m.path, m.s), q = proj(w), fade = depthFade(q[2]), r = 2.2 * q[3] / 90;
      if (Math.abs(w[1] - BUS_Y) < 0.01 && Math.abs(w[2]) < 0.01) {
        if (m.lastX !== null && (m.lastX - IDS_X) * (w[0] - IDS_X) <= 0) okFlash = 1;
        m.lastX = w[0];
      }
      for (let j = 3; j >= 1; j--) dot(proj(pointAt(m.path, m.s - j * 0.05)), r * (1 - j * 0.18), P.msg, 0.22 * fade * (4 - j) / 3, 0);
      dot(q, r, P.msg, 0.95 * fade, 2.6);
    });
    okFlash = Math.max(0, okFlash - dt * 3);

    // faux message(s) : de la prise OBD-II jusqu'à AutoCAN IDS
    for (let k = 0; k < attack.burst; k++) {
      const tt = phase - T_PLUG - k * 0.22;
      if (tt < 0) continue;
      const s = Math.min(tt * ATTACK_SPEED, ATTACK_PATH.len - k * 0.05);
      const arrived = tt * ATTACK_SPEED >= ATTACK_PATH.len;
      const life = arrived ? 1 - clamp((phase - T_CAUGHT - 0.9) / 0.8, 0, 1) : 1;
      if (life <= 0) continue;
      const q = proj(pointAt(ATTACK_PATH, s));
      const blink = arrived ? 0.6 + 0.4 * Math.sin(phase * 20) : 1;
      for (let j = 4; j >= 1 && !arrived; j--) {
        dot(proj(pointAt(ATTACK_PATH, s - j * 0.06)), 2.4 * q[3] / 90, P.attack, 0.3 * (5 - j) / 4, 0);
      }
      dot(q, 3.4 * q[3] / 90, P.attack, life * blink, 3.4);
    }
    // éclats : le faux message est neutralisé
    if (!still && sinceCaught >= 0 && sinceCaught < 1) {
      const rf = prng(1000 + cycle);
      for (let i = 0; i < 16; i++) {
        const th = rf() * 2 * Math.PI, ph = Math.acos(2 * rf() - 1), sp = 0.5 + rf() * 0.9;
        const dir = [Math.sin(ph) * Math.cos(th), Math.cos(ph), Math.sin(ph) * Math.sin(th)];
        const q = proj([IDS_C[0] + dir[0] * sp * sinceCaught, IDS_C[1] + dir[1] * sp * sinceCaught - 0.4 * sinceCaught * sinceCaught,
          IDS_C[2] + dir[2] * sp * sinceCaught]);
        dot(q, 1.6, P.attack, 1 - sinceCaught, 0);
      }
    }

    // anneau AutoCAN IDS autour du bus
    const R = 0.12, hot = alert > 0;
    ctx.lineWidth = hot ? 2.4 : 1.8;
    ctx.strokeStyle = hot ? rgba(P.attack, 0.55 + 0.45 * alert) : rgba(P.hi, 0.55 + 0.45 * okFlash);
    ctx.beginPath();
    for (let i = 0; i <= 32; i++) {
      const a = (2 * Math.PI * i) / 32, q = proj([IDS_X, BUS_Y + R * Math.cos(a), R * Math.sin(a)]);
      i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]);
    }
    ctx.stroke();
    if (sinceCaught >= 0 && sinceCaught < 1.1) {
      for (let j = 0; j < 2; j++) {
        const u = clamp(sinceCaught / 1.1 - j * 0.25, 0, 1);
        if (u <= 0) continue;
        const rr = R + 0.5 * u;
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = rgba(P.attack, 0.7 * (1 - u));
        ctx.beginPath();
        for (let i = 0; i <= 32; i++) {
          const a = (2 * Math.PI * i) / 32, q = proj([IDS_X, BUS_Y + rr * Math.cos(a), rr * Math.sin(a)]);
          i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]);
        }
        ctx.stroke();
      }
    }

    // étiquettes
    ctx.globalCompositeOperation = "source-over";
    const big = W >= 360;
    const pIds = proj([IDS_X, BUS_Y - R, 0]), pObd = nodesProj[NODES.indexOf(OBD)];
    if (big) {
      // chaque étiquette du côté opposé à l'autre (et l'une au-dessus) pour qu'elles ne se touchent pas
      const obdRight = pObd[0] >= pIds[0];
      ctx.textAlign = obdRight ? "left" : "right";
      label(pObd, "Prise OBD-II", P.soft, obdRight ? 10 : -10, -12);
      ctx.textAlign = obdRight ? "right" : "left";
      label(pIds, "AutoCAN IDS", P.soft, obdRight ? -8 : 8, 14);
      ctx.textAlign = "left";
      windowStrip(still ? T_CAUGHT + 0.6 : t);
    }
    // survol : nom du calculateur le plus proche du pointeur
    if (ptr.inside && !ptr.drag) {
      let best = -1, bd = 24;
      nodesProj.forEach((q, i) => { const d = Math.hypot(q[0] - ptr.x, q[1] - ptr.y); if (d < bd) { bd = d; best = i; } });
      if (best >= 0 && !NODES[best].obd) {
        const q = nodesProj[best];
        ctx.textAlign = "left";
        label(q, NODES[best].label, P.text, 10, -12, 600);
      }
    }
    if (sinceCaught >= 0 && sinceCaught < 3.2) {
      const pTop = proj([IDS_X, BUS_Y + R, 0]);
      ctx.globalAlpha = net * clamp(Math.min(sinceCaught / 0.3, (3.2 - sinceCaught) / 0.4), 0, 1);
      pill(pTop[0] + 14, pTop[1] - (big ? 58 : 48), attack.name, big ? attack.by : null, P.attack);
    }
    ctx.globalAlpha = 1;
  }

  // ---------- boucle ----------
  let raf = 0, last = 0, alive = true;
  const t0 = performance.now();
  function loop(now) {
    if (!alive) return;
    const dt = Math.min(0.05, (now - last) / 1000 || 0.016);
    last = now;
    frame((now - t0) / 1000, dt, false);
    raf = requestAnimationFrame(loop);
  }
  function drawStill() {
    seedStatic();
    frame(T_CAUGHT + 0.6, 0, true);
  }
  function startOrStill() {
    cancelAnimationFrame(raf);
    if (reduced()) { drawStill(); return; }
    last = performance.now();
    raf = requestAnimationFrame(loop);
  }
  function resize() {
    const r = canvas.getBoundingClientRect();
    W = Math.max(0, Math.round(r.width)); H = Math.max(0, Math.round(r.height));
    DPR = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.max(1, Math.round(W * DPR)); canvas.height = Math.max(1, Math.round(H * DPR));
    focal = Math.min(1.3 * W, 2.25 * H);
    focalEff = focal;
    cx = W / 2; cy = H * 0.56;
    if (reduced()) drawStill();
  }
  const ro = window.ResizeObserver ? new ResizeObserver(resize) : null;
  if (ro) ro.observe(canvas); else window.addEventListener("resize", resize);
  const onMq = () => startOrStill();
  if (mq) (mq.addEventListener ? mq.addEventListener("change", onMq) : mq.addListener(onMq));
  resize();
  startOrStill();

  return {
    setTheme(theme, colors) { applyTheme(theme, colors); if (reduced()) drawStill(); },
    resize,
    stop() {
      alive = false;
      cancelAnimationFrame(raf);
      if (ro) ro.disconnect(); else window.removeEventListener("resize", resize);
      if (mq) (mq.removeEventListener ? mq.removeEventListener("change", onMq) : mq.removeListener(onMq));
      canvas.removeEventListener("pointerdown", onDown);
      canvas.removeEventListener("pointermove", onMove);
      canvas.removeEventListener("pointerup", onUp);
      canvas.removeEventListener("pointercancel", onUp);
      canvas.removeEventListener("pointerleave", onLeave);
    },
  };
}

// ---------- Composant Streamlit (st.components.v2) ----------
// Une scène par instance montée ; les couleurs suivent le thème Streamlit (variables --st-*).
const INSTANCES = new WeakMap();

function lireTheme(host) {
  const css = getComputedStyle(host);
  const val = (nom) => css.getPropertyValue(nom).trim();
  const fond = val("--st-background-color");
  let clair = true;
  const m6 = /^#([0-9a-f]{6})$/i.exec(fond);
  const mrgb = /^rgba?\(([^)]+)\)$/i.exec(fond);
  let rgb = null;
  if (m6) { const n = parseInt(m6[1], 16); rgb = [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  else if (mrgb) rgb = mrgb[1].split(",").slice(0, 3).map(parseFloat);
  if (rgb) clair = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] > 128;
  return {
    theme: clair ? "light" : "dark",
    colors: { primary: val("--st-primary-color"), red: val("--st-red-color"), text: val("--st-text-color") || null },
    font: val("--st-font") || null,
  };
}

export default function (component) {
  const { parentElement, data } = component;
  const host = parentElement.host ?? parentElement;
  const boite = parentElement.querySelector(".v3d");
  const canvas = parentElement.querySelector("canvas");
  if (!boite || !canvas) return;
  boite.style.height = ((data && data.height) || 420) + "px";
  const t = lireTheme(host);
  let inst = INSTANCES.get(parentElement);
  if (!inst) {
    inst = { scene: autocanScene(canvas, { theme: t.theme, colors: t.colors, font: t.font }) };
    INSTANCES.set(parentElement, inst);
  } else {
    inst.scene.setTheme(t.theme, t.colors);
    inst.scene.resize();
  }
  return () => {
    const i = INSTANCES.get(parentElement);
    if (i) { i.scene.stop(); INSTANCES.delete(parentElement); }
  };
}
