// Runs in a page. Returns for each font, for each sample, how many blocks and how many labels were drawn.
async function measure({ fonts, samples, wider, canvas }) {
  const out = [], size = 20, pen = document.createElement("canvas").getContext("2d"), line = document.createElement("span");
  line.style.cssText = `position:absolute;white-space:pre;font-size:${size}px`; document.body.append(line);
  for (const f of fonts) {
    for (const k of ["plain", "block", "label"]) { const face = new FontFace(f.name + k, `url(${f.name}-${k}${f.suffix})`); await face.load(); document.fonts.add(face); }
    const width = (t, k) => { if (canvas) { pen.font = `${size}px "${f.name}${k}"`; return pen.measureText(t).width; } line.style.fontFamily = `"${f.name}${k}"`; line.textContent = t; return line.getBoundingClientRect().width; };
    out.push(samples.map(([, t]) => { const w = width(t, "plain"); return ["block", "label"].map(k => Math.round((width(t, k) - w) / (wider / f.upem * size) * 10) / 10); }));
  }
  line.remove(); return out;
}
