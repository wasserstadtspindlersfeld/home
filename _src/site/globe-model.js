// Draws the building of the snow globe, and the snow around it, straight on the graphics chip (WebGL 2).
// The shape and its light were worked out ahead of time (_src/front/globe_model.py): every corner of the model
// knows how much light reaches it from the sky, the windows, the lamps and the snow. Only the sun shines here,
// so its shadows wander while the globe turns. The colours go through the same curve as the rendered pictures.
const SPAN = 2.8, K = 84 / 36; // how the model is stored, and the lens of the pictures
const SUN = { day: [[-0.3716, -0.7033, 0.606], [0.955, 0.833, 0.679]], night: [[-0.3667, -0.6442, 0.6712], [0.152, 0.206, 0.382]] };
const SHADE = 1536, REACH = 2.9; // the shadow picture: its size, and how far it reaches from the middle

const COMMON = `#version 300 es
precision highp float;
uniform vec2 uTurn; uniform vec3 uSun;
vec3 turn(vec3 p) { return vec3(p.x * uTurn.x - p.y * uTurn.y, p.x * uTurn.y + p.y * uTurn.x, p.z); }
vec3 unpack(vec3 a) { return a * ${(2 * SPAN).toFixed(1)} - vec3(${SPAN}, ${SPAN}, 0.6); }
vec3 toSun(vec3 p) { vec3 r = normalize(vec3(uSun.y, -uSun.x, 0.0)), u = cross(uSun, r); return vec3(dot(p, r), dot(p, u) - 0.25, dot(p, uSun)) / ${REACH}; }
`;
const SHADOW_V = `${COMMON} in vec3 aPlace; void main() { vec3 s = toSun(turn(unpack(aPlace))); gl_Position = vec4(s.xy, -s.z, 1.0); }`;
const SHADOW_F = `#version 300 es
precision mediump float; void main() {}`;
const MODEL_V = `${COMMON}
in vec3 aPlace; in vec2 aFace; in vec3 aLight; in float aStuff;
uniform vec3 uColour[64]; uniform vec3 uGlow[64]; uniform vec3 uShine;
out vec3 vBase; out vec3 vSun; out vec3 vShade;
void main() {
  vec3 n = vec3(aFace, 1.0 - abs(aFace.x) - abs(aFace.y));
  if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * vec2(n.x < 0.0 ? -1.0 : 1.0, n.y < 0.0 ? -1.0 : 1.0);
  vec3 p = turn(unpack(aPlace)); n = turn(normalize(n));
  int stuff = int(aStuff + 0.5);
  vec3 colour = uColour[stuff];
  vBase = colour * exp2(aLight * 11.0 - 8.0) + uGlow[stuff];
  vSun = colour * uShine * max(0.0, dot(n, uSun));
  vShade = toSun(p + n * 0.014) * 0.5 + 0.5; vShade.z = 1.0 - vShade.z;
  vec2 e = vec2(p.y + 13.5, p.z - 7.4), f = vec2(13.5, -6.1) / ${Math.hypot(13.5, 6.1).toFixed(5)}; // the camera of the pictures
  float depth = dot(e, f);
  gl_Position = vec4(2.0 * ${K.toFixed(5)} * vec2(p.x, e.y * f.x - e.x * f.y), (depth * 30.0 - 400.0) / 10.0, depth);
}`;
const MODEL_F = `#version 300 es
precision highp float; precision highp sampler2DShadow;
in vec3 vBase; in vec3 vSun; in vec3 vShade; uniform sampler2DShadow uShadow; uniform float uLight; out vec4 colour;
vec3 film(vec3 c) { // AgX, medium high contrast
  c = max(c * mat3(0.7454, 0.2125, 0.07, 0.0789, 0.8512, 0.1305, 0.0605, 0.1295, 0.8473), 1e-10);
  c = clamp((log2(c) + 12.47393) / 16.5, 0.0, 1.0);
  c = -0.0022 + 1.0975 * pow(1.0 + exp(-9.9721 * (c - 0.5856)), vec3(-1.3923));
  return clamp(c * mat3(1.2735, -0.2391, -0.0939, -0.095, 1.0706, -0.0421, -0.1017, -0.1595, 1.1997), 0.0, 1.0);
}
void main() {
  float lit = 0.0;
  for (int x = -1; x < 2; x++) for (int y = -1; y < 2; y++) lit += texture(uShadow, vShade + vec3(vec2(x, y) * ${(2.4 / SHADE).toFixed(6)}, -0.0012));
  colour = vec4(film((vBase + vSun * lit / 9.0) * uLight), 1.0);
}`;
const COPY_V = `#version 300 es
uniform vec2 uPart; out vec2 vAt; void main() { vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); vAt = p * uPart; gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
const COPY_F = `#version 300 es
precision mediump float; in vec2 vAt; uniform sampler2D uPicture; out vec4 colour; void main() { colour = texture(uPicture, vAt); }`;
const SNOW_V = `#version 300 es
in vec3 aFlake; uniform float uSide; out float vSoft; out float vPale;
void main() { gl_Position = vec4(aFlake.x * 2.0 - 1.0, 1.0 - aFlake.y * 2.0, 0.0, 1.0); float d = aFlake.z * uSide / 280.0; vPale = min(1.0, 0.55 + aFlake.z * 0.25); gl_PointSize = d + 1.5; vSoft = d + 1.5; }`;
const SNOW_F = `#version 300 es
precision mediump float; in float vSoft; in float vPale; out vec4 colour;
void main() { float a = clamp((0.5 - length(gl_PointCoord - 0.5)) * vSoft, 0.0, 1.0) * vPale; colour = vec4(a); }`;

// the files keep every row of numbers as steps from one to the next, low and high halves apart: that packs well
function reader(buffer) {
  const bytes = new Uint8Array(buffer);
  let at = 0;
  return {
    head: (n) => { const v = new Uint32Array(buffer, at, n); at += n * 4; return v; },
    floats: (n) => { const v = new Float32Array(buffer, at, n); at += n * 4; return v; },
    plain: (n) => { const v = bytes.subarray(at, at + n); at += n; return v; },
    steps(n, wide, out, first, stride) {
      let sum = 0;
      for (let i = 0; i < n; i++) { sum += bytes[at + i] + (wide ? bytes[at + n + i] << 8 : 0); out[first + i * stride] = sum; }
      at += wide ? 2 * n : n;
    },
  };
}
const get = async (url) => { const r = await fetch(url); if (!r.ok) throw new Error(url); return r.arrayBuffer(); };

export async function loadModel(url) {
  const r = reader(await get(url)), [corners, count, stuffs] = r.head(4), table = r.floats(stuffs * 9);
  const shape = new ArrayBuffer(corners * 8), wide = new Uint16Array(shape), small = new Uint8Array(shape);
  for (let c = 0; c < 3; c++) r.steps(corners, true, wide, c, 4);
  for (let c = 0; c < 2; c++) r.steps(corners, false, small, 6 + c, 8);
  const stuff = r.plain(corners), a = r.plain(count), b = r.plain(count), d = r.plain(count), order = new Uint32Array(count);
  for (let i = 0, top = 0; i < count; i++) { const v = top - (a[i] | (b[i] << 8) | (d[i] << 16)); order[i] = v; if (v >= top) top = v + 1; }
  const column = (from) => { const v = new Float32Array(192); for (let i = 0; i < stuffs; i++) v.set(table.subarray(i * 9 + from, i * 9 + from + 3), i * 3); return v; };
  return { corners, count, shape, order, stuff, colour: column(0), glow: { day: column(3), night: column(6) } };
}
export async function loadLight(url, { corners, stuff }) {
  const r = reader(await get(url)), light = new Uint8Array(corners * 4);
  [1, 0, 2].forEach((c) => r.steps(corners, false, light, c, 4)); // green, and how much more or less red and blue there is
  for (let i = 0; i < corners * 4; i += 4) { light[i] += light[i + 1]; light[i + 2] += light[i + 1]; light[i + 3] = stuff[i / 4]; }
  return light;
}

export function createPainter(canvas, flakes) {
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: false, depth: false, powerPreference: 'high-performance' });
  if (!gl) return null;
  const program = (v, f) => {
    const p = gl.createProgram();
    [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(([type, text]) => { const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(p, s); });
    ['aPlace', 'aFace', 'aLight', 'aStuff', 'aFlake'].forEach((n, i) => gl.bindAttribLocation(p, i === 4 ? 0 : i, n));
    gl.linkProgram(p);
    const u = new Proxy({}, { get: (seen, n) => (seen[n] === undefined ? (seen[n] = gl.getUniformLocation(p, n)) : seen[n]) });
    return { p, u };
  };
  const texture = () => {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]].forEach(([k, v]) => gl.texParameteri(gl.TEXTURE_2D, k, v));
    return t;
  };
  let g, model = null, light = null, side = 0, fresh = false;

  function build() { // everything that lives on the graphics chip; also after the browser took it away for a while
    g = { shadow: program(SHADOW_V, SHADOW_F), model: program(MODEL_V, MODEL_F), copy: program(COPY_V, COPY_F), snow: program(SNOW_V, SNOW_F) };
    g.shade = texture();
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SHADE, SHADE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
    g.shadeTarget = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, g.shadeTarget);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, g.shade, 0);
    gl.drawBuffers([gl.NONE]);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    g.empty = gl.createVertexArray();
    g.air = gl.createVertexArray();
    g.flakes = gl.createBuffer();
    gl.bindVertexArray(g.air);
    gl.bindBuffer(gl.ARRAY_BUFFER, g.flakes);
    gl.bufferData(gl.ARRAY_BUFFER, flakes.byteLength, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);
    if (model) shape();
    if (light) dress();
    if (side) rooms();
  }
  function shape() {
    g.house = gl.createVertexArray();
    gl.bindVertexArray(g.house);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, model.shape, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.UNSIGNED_SHORT, true, 8, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.BYTE, true, 8, 6);
    g.light = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, g.light);
    gl.bufferData(gl.ARRAY_BUFFER, model.corners * 4, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 3, gl.UNSIGNED_BYTE, true, 4, 0);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 1, gl.UNSIGNED_BYTE, false, 4, 3);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, model.order, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
  }
  function dress() { // the light of the day or of the night
    const { mode, bytes } = light, [sun, shine] = SUN[mode];
    gl.bindBuffer(gl.ARRAY_BUFFER, g.light);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, bytes);
    gl.useProgram(g.shadow.p);
    gl.uniform3fv(g.shadow.u.uSun, sun);
    gl.useProgram(g.model.p);
    const { u } = g.model;
    gl.uniform3fv(u.uSun, sun); gl.uniform3fv(u.uShine, shine);
    gl.uniform3fv(u.uColour, model.colour); gl.uniform3fv(u.uGlow, model.glow[mode]);
    gl.uniform1f(u.uLight, mode === 'night' ? 2 ** 0.2 : 1);
  }
  function rooms() { // where the model is painted, with smooth edges, before it goes onto the page
    [g.rough, g.roughDepth].forEach((r) => gl.deleteRenderbuffer(r || null));
    gl.deleteTexture(g.picture || null);
    const many = Math.min(4, gl.getParameter(gl.MAX_SAMPLES)), store = (format) => { const r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, many, format, side, side); return r; };
    g.rough = store(gl.RGBA8); g.roughDepth = store(gl.DEPTH_COMPONENT24);
    g.roughTarget ||= gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, g.roughTarget);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, g.rough);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, g.roughDepth);
    g.picture = texture();
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, side, side);
    g.pictureTarget ||= gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, g.pictureTarget);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, g.picture, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    fresh = false;
  }
  let part = 1;
  build();

  return {
    get ready() { return !!(model && light); },
    get lost() { return gl.isContextLost(); },
    rebuild() { build(); },
    size(pixels) { if (pixels === side) return; side = canvas.width = canvas.height = pixels; if (side && !gl.isContextLost()) rooms(); },
    give(m, mode, bytes) { if (model !== m) { model = m; shape(); } light = { mode, bytes }; dress(); },
    // the building, turned by so many radians; `fine` is how much of the full sharpness it gets
    paint(radians, fine) {
      const c = Math.cos(radians), s = Math.sin(radians), px = Math.round(side * fine);
      gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE);
      gl.bindVertexArray(g.house);
      gl.bindFramebuffer(gl.FRAMEBUFFER, g.shadeTarget);
      gl.viewport(0, 0, SHADE, SHADE);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2);
      gl.useProgram(g.shadow.p);
      gl.uniform2f(g.shadow.u.uTurn, c, s);
      gl.drawElements(gl.TRIANGLES, model.count, gl.UNSIGNED_INT, 0);
      gl.disable(gl.POLYGON_OFFSET_FILL);
      gl.bindFramebuffer(gl.FRAMEBUFFER, g.roughTarget);
      gl.viewport(0, 0, px, px);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.useProgram(g.model.p);
      gl.bindTexture(gl.TEXTURE_2D, g.shade);
      gl.uniform2f(g.model.u.uTurn, c, s);
      gl.drawElements(gl.TRIANGLES, model.count, gl.UNSIGNED_INT, 0);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, g.roughTarget);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, g.pictureTarget);
      gl.blitFramebuffer(0, 0, px, px, 0, 0, px, px, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.invalidateFramebuffer(gl.READ_FRAMEBUFFER, [gl.COLOR_ATTACHMENT0, gl.DEPTH_ATTACHMENT]);
      part = px / side; fresh = true;
    },
    // the building as it was painted last, and the snow in front of it
    show(falling) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, side, side);
      gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      if (fresh) {
        gl.bindVertexArray(g.empty);
        gl.useProgram(g.copy.p);
        gl.bindTexture(gl.TEXTURE_2D, g.picture);
        gl.uniform2f(g.copy.u.uPart, part, part);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
      if (!falling) return;
      gl.bindVertexArray(g.air);
      gl.bindBuffer(gl.ARRAY_BUFFER, g.flakes);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, flakes, 0, falling * 3);
      gl.useProgram(g.snow.p);
      gl.uniform1f(g.snow.u.uSide, side);
      gl.drawArrays(gl.POINTS, 0, falling);
    },
  };
}
