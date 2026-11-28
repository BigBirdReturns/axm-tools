/* Render saved coordinates. Physics runs only in the published Python experiment. */
(() => {
  "use strict";
  const canvas = document.getElementById("experiment-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d", {alpha: false, willReadFrequently: true});
  const ui = Object.fromEntries(["case", "play", "reset", "next", "frame", "time", "state", "object", "object-state"].map(key => [key, document.getElementById(`experiment-${key}`)]));
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const colors = ["#216860", "#b66b30", "#3c638e", "#9b4656", "#677c30", "#6955a0", "#11818a", "#a07114", "#526272"];
  let cases = [], selected = 0, frame = 0, objectId = "", playing = false, origin = 0, request = 0, bounds = null;

  function require(value, message) {
    if (!value) throw new Error(message);
  }
  function triple(value) {
    return Array.isArray(value) && value.length === 3 && value.every(Number.isFinite);
  }
  function platformBounds(platform) {
    const min = platform.min_m || platform.min;
    const max = platform.max_m || platform.max;
    if (triple(min) && triple(max)) {
      require(min.every((v, index) => v <= max[index]), "Platform bounds are reversed.");
      return {xmin: min[0], xmax: max[0], zmin: min[2], zmax: max[2]};
    }
    const center = platform.center_m || platform.center;
    const half = platform.half_extents_m || platform.half_extents;
    if (triple(center) && triple(half) && half.every(v => v >= 0)) {
      return {xmin: center[0] - half[0], xmax: center[0] + half[0], zmin: center[2] - half[2], zmax: center[2] + half[2]};
    }
    throw new Error("Unsupported platform geometry in the saved record.");
  }
  function validate(record) {
    require(Array.isArray(record.cases) && record.cases.length > 0, "The saved record contains no cases.");
    const ids = new Set();
    for (const item of record.cases) {
      require(typeof item.id === "string" && !ids.has(item.id), "Each case needs a unique ID.");
      ids.add(item.id);
      require(Number.isInteger(item.frames) && item.frames >= 2, "Invalid sample count.");
      require(Number.isFinite(item.fps) && item.fps > 0, "Invalid sample rate.");
      require(Number.isFinite(item.timestep_s) && item.timestep_s > 0, "Invalid simulation timestep.");
      require(Array.isArray(item.frame_times_s) && item.frame_times_s.length === item.frames, "Sample times do not match the sample count.");
      require(item.frame_times_s.every((t, i, arr) => Number.isFinite(t) && t >= 0 && (i === 0 || t > arr[i - 1])), "Sample times must increase.");
      require(Array.isArray(item.balls) && item.balls.length > 0, "No objects are recorded.");
      const ballIds = new Set();
      for (const ball of item.balls) {
        require(typeof ball.id === "string" && !ballIds.has(ball.id), "Each object needs a unique ID.");
        ballIds.add(ball.id);
        require(Number.isFinite(ball.r) && ball.r > 0, "Invalid object radius.");
        require(Array.isArray(ball.traj) && ball.traj.length === item.frames && ball.traj.every(triple), "An object trajectory has invalid or missing coordinates.");
      }
      require(item.scene && Number.isFinite(item.scene.floor_z_m) && Array.isArray(item.scene.platforms), "The scene needs its declared floor and platforms.");
      item.platformBounds = item.scene.platforms.map(platformBounds);
    }
    return record.cases;
  }
  function measure(items) {
    let xmin = Infinity, xmax = -Infinity, zmin = Infinity, zmax = -Infinity;
    for (const item of items) {
      zmin = Math.min(zmin, item.scene.floor_z_m);
      for (const box of item.platformBounds) {
        xmin = Math.min(xmin, box.xmin); xmax = Math.max(xmax, box.xmax);
        zmin = Math.min(zmin, box.zmin); zmax = Math.max(zmax, box.zmax);
      }
      for (const ball of item.balls) for (const [x, , z] of ball.traj) {
        xmin = Math.min(xmin, x - ball.r); xmax = Math.max(xmax, x + ball.r);
        zmin = Math.min(zmin, z - ball.r); zmax = Math.max(zmax, z + ball.r);
      }
    }
    const pad = Math.max((xmax - xmin) * 0.08, 0.06);
    return {xmin: xmin - pad, xmax: xmax + pad, zmin: zmin - 0.04, zmax: zmax + 0.09};
  }
  function tickStep(span) {
    const rough = span / 5, power = 10 ** Math.floor(Math.log10(rough));
    return [1, 2, 5, 10].map(v => v * power).find(v => v >= rough) || power * 10;
  }
  function tickText(value) {
    return Number(value.toFixed(3)).toString();
  }
  function draw() {
    if (!cases.length || !ctx) return;
    const item = cases[selected], rect = canvas.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = Math.max(rect.width, 250), height = Math.max(rect.height, 200);
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr); canvas.height = Math.round(height * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height); ctx.fillStyle = "#fbfcf6"; ctx.fillRect(0, 0, width, height);
    const margin = {left: 49, right: 21, top: 29, bottom: 43};
    const scale = Math.min((width - margin.left - margin.right) / (bounds.xmax - bounds.xmin), (height - margin.top - margin.bottom) / (bounds.zmax - bounds.zmin));
    const plotWidth = (bounds.xmax - bounds.xmin) * scale, plotHeight = (bounds.zmax - bounds.zmin) * scale;
    const left = margin.left + (width - margin.left - margin.right - plotWidth) / 2;
    const top = margin.top + (height - margin.top - margin.bottom - plotHeight) / 2;
    const px = x => left + (x - bounds.xmin) * scale;
    const py = z => top + (bounds.zmax - z) * scale;
    const floor = py(item.scene.floor_z_m);
    ctx.fillStyle = "#e1e7dc"; ctx.fillRect(left, floor, plotWidth, Math.max(0, top + plotHeight - floor));
    ctx.font = "10px ui-monospace, monospace"; ctx.lineWidth = 1;
    const stepX = tickStep(bounds.xmax - bounds.xmin), stepZ = tickStep(bounds.zmax - bounds.zmin);
    for (let x = Math.ceil(bounds.xmin / stepX) * stepX; x <= bounds.xmax + 1e-9; x += stepX) {
      ctx.strokeStyle = "#dfe7df"; ctx.beginPath(); ctx.moveTo(px(x), top); ctx.lineTo(px(x), top + plotHeight); ctx.stroke();
      ctx.fillStyle = "#556b63"; ctx.textAlign = "center"; ctx.fillText(tickText(x), px(x), top + plotHeight + 17);
    }
    for (let z = Math.ceil(bounds.zmin / stepZ) * stepZ; z <= bounds.zmax + 1e-9; z += stepZ) {
      ctx.strokeStyle = "#dfe7df"; ctx.beginPath(); ctx.moveTo(left, py(z)); ctx.lineTo(left + plotWidth, py(z)); ctx.stroke();
      ctx.fillStyle = "#556b63"; ctx.textAlign = "right"; ctx.fillText(tickText(z), left - 9, py(z) + 3);
    }
    ctx.strokeStyle = "#677f6e"; ctx.beginPath(); ctx.moveTo(left, floor); ctx.lineTo(left + plotWidth, floor); ctx.stroke();
    ctx.fillStyle = "#465f53"; ctx.textAlign = "left"; ctx.fillText("Z (m)", left, top - 12);
    ctx.textAlign = "right"; ctx.fillText("X (m)", left + plotWidth, top + plotHeight + 32);
    for (const box of item.platformBounds) {
      ctx.fillStyle = "#bdcdb7"; ctx.strokeStyle = "#6e8669";
      ctx.fillRect(px(box.xmin), py(box.zmax), (box.xmax - box.xmin) * scale, (box.zmax - box.zmin) * scale);
      ctx.strokeRect(px(box.xmin), py(box.zmax), (box.xmax - box.xmin) * scale, (box.zmax - box.zmin) * scale);
    }
    const sorted = item.balls.map((ball, index) => ({ball, index})).sort((a, b) => b.ball.r - a.ball.r);
    for (const {ball, index} of sorted) {
      const color = colors[index % colors.length], chosen = ball.id === objectId;
      ctx.strokeStyle = color; ctx.globalAlpha = chosen ? .6 : .18; ctx.lineWidth = chosen ? 1.5 : 1;
      ctx.beginPath();
      for (let sample = Math.max(0, frame - 15); sample <= frame; sample++) {
        const point = ball.traj[sample];
        if (sample === Math.max(0, frame - 15)) ctx.moveTo(px(point[0]), py(point[2]));
        else ctx.lineTo(px(point[0]), py(point[2]));
      }
      ctx.stroke(); ctx.globalAlpha = 1;
      const point = ball.traj[frame];
      ctx.beginPath(); ctx.arc(px(point[0]), py(point[2]), ball.r * scale, 0, Math.PI * 2);
      ctx.fillStyle = color; ctx.globalAlpha = .08; ctx.fill(); ctx.globalAlpha = .9; ctx.strokeStyle = color; ctx.lineWidth = 1.25; ctx.stroke(); ctx.globalAlpha = 1;
    }
    const chosen = item.balls.find(ball => ball.id === objectId);
    if (chosen) {
      const point = chosen.traj[frame];
      ctx.beginPath(); ctx.arc(px(point[0]), py(point[2]), chosen.r * scale, 0, Math.PI * 2);
      ctx.strokeStyle = "#112d30"; ctx.lineWidth = 2.4; ctx.stroke();
      ctx.fillStyle = "#112d30"; ctx.beginPath(); ctx.arc(px(point[0]), py(point[2]), 1.2, 0, Math.PI * 2); ctx.fill();
      ui["object-state"].textContent = `${chosen.id} · r ${chosen.r.toFixed(3)} m · X ${point[0].toFixed(6)} · Y ${point[1].toFixed(6)} · Z ${point[2].toFixed(6)} m`;
    }
    ui.frame.value = String(frame);
    ui.time.textContent = `${item.frame_times_s[frame].toFixed(2)} / ${item.frame_times_s.at(-1).toFixed(2)} s`;
    ui.next.disabled = frame === item.frames - 1;
  }
  function announce(prefix = "Paused") {
    const item = cases[selected];
    ui.state.textContent = `${prefix} · saved sample ${frame + 1} of ${item.frames} · ${item.balls.length} recorded objects.`;
  }
  function pause(announceState = true) {
    playing = false; cancelAnimationFrame(request); ui.play.textContent = "Play"; ui.play.setAttribute("aria-pressed", "false");
    if (announceState && cases.length) announce();
  }
  function step(now) {
    if (!playing) return;
    const item = cases[selected], elapsed = (now - origin) / 1000;
    while (frame < item.frames - 1 && item.frame_times_s[frame + 1] <= elapsed) frame++;
    draw();
    if (frame === item.frames - 1) { pause(false); announce("Finished"); }
    else request = requestAnimationFrame(step);
  }
  function chooseCase(index) {
    pause(false); selected = index; frame = 0;
    const item = cases[selected];
    ui.frame.max = String(item.frames - 1);
    ui.object.replaceChildren(...item.balls.map(ball => {
      const option = document.createElement("option"); option.value = ball.id; option.textContent = `${ball.id} · r ${ball.r.toFixed(3)} m`; return option;
    }));
    if (!item.balls.some(ball => ball.id === objectId)) objectId = item.balls[0].id;
    ui.object.value = objectId;
    draw(); announce();
  }
  async function init() {
    try {
      require(ctx, "Canvas is unavailable in this browser.");
      const response = await fetch("data/public-experiment.json", {credentials: "omit", cache: "no-cache"});
      require(response.ok, `Saved record request failed (${response.status}).`);
      cases = validate(await response.json()); bounds = measure(cases);
      ui.case.replaceChildren(...cases.map((item, index) => {
        const option = document.createElement("option"); option.value = String(index);
        const label = item.world_variant === "bench" ? "Raised supports" : item.world_variant === "floor" ? "Floor" : (item.world_variant || item.id).replaceAll("_", " ");
        option.textContent = `${label} · Δt ${item.timestep_s} s`; return option;
      }));
      for (const key of ["case", "play", "reset", "next", "frame", "object"]) ui[key].disabled = false;
      ui.play.setAttribute("aria-pressed", "false");
      ui.case.addEventListener("change", () => chooseCase(Number(ui.case.value)));
      ui.object.addEventListener("change", () => { objectId = ui.object.value; draw(); });
      ui.play.addEventListener("click", () => {
        if (playing) { pause(); return; }
        const item = cases[selected];
        if (frame === item.frames - 1) frame = 0;
        playing = true; origin = performance.now() - item.frame_times_s[frame] * 1000;
        ui.play.textContent = "Pause"; ui.play.setAttribute("aria-pressed", "true"); announce("Playing saved samples"); request = requestAnimationFrame(step);
      });
      ui.reset.addEventListener("click", () => { pause(false); frame = 0; draw(); announce(); });
      ui.next.addEventListener("click", () => { pause(false); frame = Math.min(frame + 1, cases[selected].frames - 1); draw(); announce(); });
      ui.frame.addEventListener("input", () => { pause(false); frame = Math.max(0, Math.min(Number(ui.frame.value), cases[selected].frames - 1)); draw(); announce(); });
      document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
      motion.addEventListener("change", event => { if (event.matches) pause(); });
      if ("ResizeObserver" in window) new ResizeObserver(draw).observe(canvas);
      else window.addEventListener("resize", draw);
      if ("IntersectionObserver" in window) {
        new IntersectionObserver(entries => { if (entries.some(entry => entry.isIntersecting)) draw(); }, {threshold: 0.05}).observe(canvas);
      }
      canvas.addEventListener("contextrestored", draw);
      chooseCase(0);
    } catch (error) {
      pause(false);
      for (const key of ["case", "play", "reset", "next", "frame", "object"]) ui[key].disabled = true;
      ui.state.textContent = `Saved trajectory unavailable: ${error.message}`;
      console.error("Research Studio recorded trajectory:", error);
    }
  }
  init();
})();
