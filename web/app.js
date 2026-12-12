const byId = (id) => document.getElementById(id);
const composer = byId("composer");
const input = byId("request");
const messages = byId("messages");
const activity = byId("activity");
const trace = byId("trace-list");
const traceDialog = byId("trace-dialog");
const challengeDialog = byId("challenge-dialog");
const challengeForm = byId("challenge-form");
const challengeBudget = byId("challenge-budget");
const challengeFormation = byId("challenge-formation");
const money = new Intl.NumberFormat("tr-TR", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
const decimal = new Intl.NumberFormat("tr-TR", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
const FORMATIONS = {
  "4-2-3-1": {
    SF: [50, 16, "Santrafor"], SLK: [18, 33, "Sol kanat"], "10": [50, 35, "10 numara"], SGK: [82, 33, "Sağ kanat"],
    "6-1": [35, 54, "6 numara"], "6-2": [65, 54, "6 numara"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-3-3": {
    SF: [50, 16, "Santrafor"], SLK: [18, 28, "Sol kanat"], SGK: [82, 28, "Sağ kanat"],
    "8-1": [28, 48, "8 numara"], "6": [50, 56, "6 numara"], "8-2": [72, 48, "8 numara"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-4-2": {
    SF1: [36, 17, "Santrafor"], SF2: [64, 17, "Santrafor"],
    SLO: [15, 42, "Sol orta saha"], "8-1": [38, 48, "8 numara"], "8-2": [62, 48, "8 numara"], SGO: [85, 42, "Sağ orta saha"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-1-4-1": {
    SF: [50, 16, "Santrafor"],
    SLO: [15, 38, "Sol orta saha"], "8-1": [38, 40, "8 numara"], "8-2": [62, 40, "8 numara"], SGO: [85, 38, "Sağ orta saha"],
    "6": [50, 56, "6 numara"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-2-2-2": {
    SF1: [36, 17, "Santrafor"], SF2: [64, 17, "Santrafor"],
    "10-1": [28, 36, "10 numara"], "10-2": [72, 36, "10 numara"],
    "6-1": [35, 54, "6 numara"], "6-2": [65, 54, "6 numara"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-3-1-2": {
    SF1: [36, 17, "Santrafor"], SF2: [64, 17, "Santrafor"],
    "10": [50, 35, "10 numara"],
    "8-1": [28, 50, "8 numara"], "6": [50, 56, "6 numara"], "8-2": [72, 50, "8 numara"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-3-2-1": {
    SF: [50, 16, "Santrafor"],
    SLK: [30, 34, "Sol kanat"], SGK: [70, 34, "Sağ kanat"],
    "8-1": [26, 51, "8 numara"], "6": [50, 56, "6 numara"], "8-2": [74, 51, "8 numara"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-4-1-1": {
    SF: [50, 16, "Santrafor"], "10": [50, 32, "10 numara"],
    SLO: [15, 48, "Sol orta saha"], "8-1": [38, 52, "8 numara"], "8-2": [62, 52, "8 numara"], SGO: [85, 48, "Sağ orta saha"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "3-5-2": {
    SF1: [36, 17, "Santrafor"], SF2: [64, 17, "Santrafor"],
    SLO: [14, 44, "Sol orta saha"], "8-1": [35, 44, "8 numara"], "6": [50, 56, "6 numara"], "8-2": [65, 44, "8 numara"], SGO: [86, 44, "Sağ orta saha"],
    STP1: [26, 73, "Stoper"], STP2: [50, 74, "Stoper"], STP3: [74, 73, "Stoper"],
    KL: [50, 90, "Kaleci"],
  },
  "3-4-3": {
    SF: [50, 16, "Santrafor"], SLK: [18, 28, "Sol kanat"], SGK: [82, 28, "Sağ kanat"],
    SLO: [15, 48, "Sol orta saha"], "8-1": [38, 50, "8 numara"], "8-2": [62, 50, "8 numara"], SGO: [85, 48, "Sağ orta saha"],
    STP1: [26, 73, "Stoper"], STP2: [50, 74, "Stoper"], STP3: [74, 73, "Stoper"],
    KL: [50, 90, "Kaleci"],
  },
  "3-4-2-1": {
    SF: [50, 16, "Santrafor"],
    "10-1": [32, 33, "10 numara"], "10-2": [68, 33, "10 numara"],
    SLO: [14, 50, "Sol orta saha"], "8-1": [38, 52, "8 numara"], "8-2": [62, 52, "8 numara"], SGO: [86, 50, "Sağ orta saha"],
    STP1: [26, 73, "Stoper"], STP2: [50, 74, "Stoper"], STP3: [74, 73, "Stoper"],
    KL: [50, 90, "Kaleci"],
  },
  "3-4-1-2": {
    SF1: [36, 17, "Santrafor"], SF2: [64, 17, "Santrafor"],
    "10": [50, 34, "10 numara"],
    SLO: [14, 50, "Sol orta saha"], "8-1": [38, 52, "8 numara"], "8-2": [62, 52, "8 numara"], SGO: [86, 50, "Sağ orta saha"],
    STP1: [26, 73, "Stoper"], STP2: [50, 74, "Stoper"], STP3: [74, 73, "Stoper"],
    KL: [50, 90, "Kaleci"],
  },
  "5-3-2": {
    SF1: [36, 17, "Santrafor"], SF2: [64, 17, "Santrafor"],
    "10": [50, 36, "10 numara"],
    "8-1": [34, 52, "8 numara"], "8-2": [66, 52, "8 numara"],
    SLB: [12, 68, "Sol bek"], STP1: [31, 74, "Stoper"], STP2: [50, 75, "Stoper"], STP3: [69, 74, "Stoper"], SGB: [88, 68, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "5-4-1": {
    SF: [50, 16, "Santrafor"],
    SLO: [15, 44, "Sol orta saha"], "8-1": [38, 48, "8 numara"], "8-2": [62, 48, "8 numara"], SGO: [85, 44, "Sağ orta saha"],
    SLB: [12, 68, "Sol bek"], STP1: [31, 74, "Stoper"], STP2: [50, 75, "Stoper"], STP3: [69, 74, "Stoper"], SGB: [88, 68, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
  "4-5-1": {
    SF: [50, 16, "Santrafor"],
    SLO: [14, 40, "Sol orta saha"], "8-1": [35, 42, "8 numara"], "6": [50, 56, "6 numara"], "8-2": [65, 42, "8 numara"], SGO: [86, 40, "Sağ orta saha"],
    SLB: [14, 72, "Sol bek"], STP1: [38, 74, "Stoper"], STP2: [62, 74, "Stoper"], SGB: [86, 72, "Sağ bek"],
    KL: [50, 90, "Kaleci"],
  },
};
const markers = {
  SF: "SF", SF1: "SF", SF2: "SF", SLK: "SK", SGK: "SK",
  "10": "10", "10-1": "10", "10-2": "10",
  "6": "6", "6-1": "6", "6-2": "6",
  "8-1": "8", "8-2": "8",
  SLO: "SO", SGO: "SO",
  SLB: "SB", STP1: "ST", STP2: "ST", STP3: "ST", SGB: "SB", KL: "KL",
};
let activeFormation = "4-2-3-1";
let layout = FORMATIONS[activeFormation];
const pitchSlots = new Map();
const steps = new Map();
const turns = new Map();
let currentTurn = null;
let socket;
let ready = false;
let busy = false;
let failed = false;
let selected = null;
let currentState = null;
let settingsMode = "start";
let lastSettings = { budget_eur: 15000000, min_rating: 0, target_average: 0, formation: "4-2-3-1" };

function el(tag, className, text) {
  const item = document.createElement(tag);
  if (className) item.className = className;
  if (text !== undefined) item.textContent = text;
  return item;
}

function latest(container) {
  container.scrollTop = container.scrollHeight;
}

function addMessage(role, text) {
  const wrapper = el("div", `message ${role}`);
  const label = el("div", "message-label");
  if (role === "assistant") label.append(el("i"));
  if (role === "assistant") {
    const avatar = el("img", "bot-avatar");
    avatar.src = "/assets/bot-avatar.svg";
    avatar.alt = "";
    label.append(avatar, document.createTextNode("Taktik & Transfer Asistanı"));
  } else {
    label.append(document.createTextNode("Sen"));
  }
  wrapper.append(label, el("div", "message-text", text));
  messages.append(wrapper);
  latest(messages);
}

function syncButtons() {
  byId("send").disabled = !ready || busy || !input.value.trim();
  byId("reset").disabled = busy && !failed;
  byId("settings").disabled = !ready || busy;
  byId("challenge-confirm").disabled = busy && settingsMode === "edit";
  byId("challenge-cancel").disabled = busy && settingsMode === "edit";
  document.querySelectorAll("[data-prompt], [data-player]").forEach((button) => {
    button.disabled = !ready || busy;
  });
}

function setConnection(text, online) {
  const light = byId("connection");
  light.classList.toggle("online", online);
  light.querySelector("span").textContent = text;
}

function resetInput() {
  input.value = "";
  input.style.height = "";
}

function send(text, extra = {}) {
  text = text.trim();
  if (!ready || busy || !text || socket.readyState !== WebSocket.OPEN) return;
  if (text.length > 800) return;
  busy = true;
  addMessage("user", text);
  socket.send(JSON.stringify({ text, slot: selected, ...extra }));
  resetInput();
  activity.textContent = "İstek işleniyor…";
  syncButtons();
}

function buildPitch(formationName = activeFormation) {
  activeFormation = FORMATIONS[formationName] ? formationName : "4-2-3-1";
  layout = FORMATIONS[activeFormation];
  const badge = byId("formation-badge");
  if (badge) {
    badge.textContent = activeFormation;
    badge.setAttribute("aria-label", `Diziliş ${activeFormation}`);
  }
  const root = byId("slots");
  root.replaceChildren();
  pitchSlots.clear();
  selected = null;
  for (const [key, [x, y, position]] of Object.entries(layout)) {
    const button = el("button", "slot");
    button.type = "button";
    button.dataset.slot = key;
    button.style.setProperty("--x", `${x}%`);
    button.style.setProperty("--y", `${y}%`);
    button.setAttribute("aria-pressed", "false");
    const marker = el("span", "slot-marker", markers[key]);
    const name = el("span", "slot-label", position);
    const clear = el("span", "slot-clear", "×");
    clear.setAttribute("role", "button");
    clear.title = "Oyuncuyu çıkar";
    clear.addEventListener("click", (event) => {
      event.stopPropagation();
      if (!ready || busy || socket.readyState !== WebSocket.OPEN) return;
      busy = true;
      syncButtons();
      socket.send(JSON.stringify({ action: "remove", slot: key, text: `${key} temizlensin` }));
    });
    button.append(marker, name, clear);
    button.addEventListener("click", () => selectSlot(key));
    pitchSlots.set(key, { button, marker, name, id: null });
    root.append(button);
  }
  drawState(null);
}

function selectSlot(key) {
  selected = selected === key ? null : key;
  for (const [id, { button }] of pitchSlots) {
    button.classList.toggle("selected", id === selected);
    button.setAttribute("aria-pressed", String(id === selected));
  }
  if (selected) {
    const role = layout[key][2];
    const occupied = currentState?.yuvalar[key]?.ad;
    input.value = occupied ? `${role} oyuncumu değiştir. Yeni oyuncu en az 70 reytingli olsun.` : `${role} öner`;
    byId("slot-hint").textContent = `${role} seçili · ${key}`;
    input.focus();
  } else {
    byId("slot-hint").textContent = "Enter ile gönder";
  }
  syncButtons();
}

function drawState(state) {
  currentState = state;
  if (state?.["diziliş"] && state["diziliş"] !== activeFormation) {
    buildPitch(state["diziliş"]);
  }
  if (state) lastSettings = { budget_eur: state["bütçe_eur"], min_rating: state.taban_reyting,
    target_average: state.hedef_ortalama, formation: state["diziliş"] || activeFormation };
  let count = 0;
  for (const [key, slot] of pitchSlots) {
    const player = state?.yuvalar[key];
    const id = player?.player_id || null;
    const position = layout[key][2];
    if (id) count += 1;
    slot.button.classList.toggle("filled", Boolean(id));
    if (id && slot.id !== id) {
      slot.button.classList.remove("just-added");
      requestAnimationFrame(() => slot.button.classList.add("just-added"));
    }
    slot.id = id;
    slot.marker.textContent = id ? (player.reyting ?? "—") : markers[key];
    slot.name.textContent = player?.ad || position;
    const description = id ? `${position}, ${player.ad}, reyting ${player.reyting ?? "bilinmiyor"}` : `${position}, boş yuva`;
    slot.button.setAttribute("aria-label", description);
    slot.button.title = description;
  }
  byId("squad-size").replaceChildren(document.createTextNode(String(count)), el("span", "", " / 11"));
  byId("formation-progress").textContent = `${count}/11`;
  const hasPlayers = count > 0;
  byId("download-squad").disabled = !hasPlayers;
  byId("share-squad").disabled = !hasPlayers;
  byId("budget").textContent = state ? money.format(state.kalan_eur) : "—";
  byId("average").textContent = state?.ortalama != null ? decimal.format(state.ortalama) : "—";
  byId("budget-limit").textContent = state ? money.format(state["bütçe_eur"]) : "—";
  byId("rating-floor").textContent = state?.taban_reyting ? String(state.taban_reyting) : "—";
  byId("rating-target").textContent = state?.hedef_ortalama ? decimal.format(state.hedef_ortalama) : "—";
  byId("squad-note").textContent = state?.challenge_tamam ? "Challenge koşulları sağlandı." :
    (count === 11 ? "İlk 11 hazır. Challenge hedefleri henüz sağlanmadı." :
      count ? `${11 - count} boş yuva` : "Oyuncu ekledikçe saha güncellenir.");
}

function openTrace(turnId = currentTurn) {
  if (!traceDialog.open) traceDialog.showModal();
  const turn = turns.get(turnId);
  if (turn) {
    turn.drawer.open = true;
    turn.drawer.scrollIntoView({ block: "start" });
  }
}

function turnStats(turn) {
  const counts = `${turn.mcp} MCP · ${turn.model} Evren`;
  turn.summary.textContent = turn.complete && !turn.mcp && !turn.model ? "Araç çağrısı yok" : counts;
  if (turn.chatSummary) {
    if (turn.complete && turn.mcp === 0) {
      turn.chatSummary.textContent = turn.model ? `${turn.model} Evren çağrısı · MCP çağrısı yok` : "Araç çağrısı yok";
    } else {
      turn.chatSummary.textContent = counts;
    }
  }
}

function startTurn(data) {
  const previous = turns.get(currentTurn);
  if (previous) {
    previous.drawer.open = false;
    if (previous.chat) previous.chat.open = false;
  }
  currentTurn = data.turn_id;

  const drawer = el("details", "trace-turn");
  drawer.dataset.turn = data.turn_id;
  drawer.open = true;
  const drawerHeader = el("summary", "trace-turn-header");
  const drawerTitle = el("span", "trace-question", data.question);
  const counters = el("span", "trace-turn-meta");
  drawerHeader.append(drawerTitle, counters);
  const drawerSteps = el("div", "trace-turn-steps");
  drawer.append(drawerHeader, drawerSteps);
  trace.append(drawer);

  const turn = { drawer, drawerSteps, summary: counters, mcp: 0, model: 0, complete: false,
    log: { turn_id: data.turn_id, kind: data.kind, question: data.question, at: data.at, events: [] } };
  if (data.kind !== "startup") {
    const chat = el("details", "chat-progress");
    chat.dataset.turn = data.turn_id;
    chat.open = true;
    const header = el("summary", "chat-progress-header");
    const chatSummary = el("span", "chat-progress-count");
    header.append(el("span", "chat-progress-title", "İşlem adımları"), chatSummary);
    const chatSteps = el("div", "chat-progress-steps");
    const jump = el("button", "trace-link", "Ayrıntılı işlem izini aç");
    jump.type = "button";
    jump.addEventListener("click", () => openTrace(data.turn_id));
    chat.append(header, chatSteps, jump);
    messages.append(chat);
    turn.chat = chat;
    turn.chatSteps = chatSteps;
    turn.chatSummary = chatSummary;
    latest(messages);
  }
  turns.set(data.turn_id, turn);
  byId("export-trace").disabled = false;
  byId("trace-count").textContent = String(Array.from(turns.values()).filter((item) => item.log.kind !== "startup").length);
  turnStats(turn);
}

function summarizeResult(result) {
  if (result.hata) return result.hata.açıklama || result.hata.kod;
  if (result.engeller?.length) return result.engeller.map((item) => item.açıklama).filter(Boolean).join(" ");
  if (result.oyuncu) {
    const player = result.oyuncu;
    return [player.ad, player["takım"], player.reyting != null ? `${player.reyting} reyting` : null,
      player.fiyat_eur != null ? money.format(player.fiyat_eur) : null].filter(Boolean).join(" · ");
  }
  if (Array.isArray(result.adaylar)) {
    const names = result.adaylar.slice(0, 2).map((p) => p.ad).filter(Boolean);
    return result.adaylar.length ? `${result.adaylar.length} aday · ${names.join(", ")}` : "Aday bulunamadı";
  }
  if ("araç_çağrısı" in result) return result["araç_çağrısı"] ? `${result["araç_çağrısı"]} MCP çağrısı seçildi` : "Metin yanıtı";
  if ("HTTP" in result) return `HTTP ${result.HTTP}`;
  if (result.kadro) return `Kadro revizyonu ${result.kadro.revizyon}`;
  return "";
}

function startTool(data) {
  const turn = turns.get(data.turn_id);
  if (!turn) return;
  if (data.layer === "model") turn.model += 1;
  else turn.mcp += 1;
  turnStats(turn);
  const record = { type: "tool", step: data.step, name: data.name, title: data.title,
    source: data.source, layer: data.layer, arguments: data.arguments };
  turn.log.events.push(record);

  const item = el("details", "trace-step");
  item.dataset.step = data.step;
  const summary = el("summary");
  const title = el("span", "step-title", data.title);
  title.append(el("small", "", `${data.name} · ${data.source}`));
  const status = el("span", "step-state", "Çalışıyor");
  summary.append(el("span", "step-number", String(data.step).padStart(2, "0")), title, status);
  const body = el("div", "trace-payload");
  body.append(el("h3", "", "Girdi"), el("pre", "", JSON.stringify(data.arguments, null, 2)));
  item.append(summary, body);
  turn.drawerSteps.append(item);
  const step = { item, body, status, record, turn };
  if (turn.chatSteps) {
    const row = el("div", "chat-step running");
    row.dataset.step = data.step;
    const label = el("div", "chat-step-label");
    label.append(el("strong", "", data.title), el("span", "chat-step-source", `${data.layer === "model" ? "Evren" : "MCP"} · ${data.source}`));
    const outcome = el("span", "chat-step-result", "Çalışıyor…");
    label.append(outcome);
    row.append(el("span", "chat-step-number", String(data.step).padStart(2, "0")), label);
    turn.chatSteps.append(row);
    step.row = row;
    step.outcome = outcome;
    latest(turn.chatSteps);
    latest(messages);
  }
  steps.set(`${data.turn_id}:${data.step}`, step);
  activity.textContent = data.title;
  if (traceDialog.open && turn.drawer.open) item.scrollIntoView({ block: "nearest" });
}

function endTool(data) {
  const step = steps.get(`${data.turn_id}:${data.step}`);
  if (!step) return;
  const rejected = data.result["başarılı"] === false;
  step.record.result = data.result;
  step.record.duration_ms = data.duration_ms;
  step.item.classList.toggle("failure", rejected);
  const flag = rejected ? (step.record.layer === "model" ? "Hata" : "Reddedildi") : "Tamamlandı";
  step.status.textContent = `${flag} · ${decimal.format(data.duration_ms)} ms`;
  const result = summarizeResult(data.result);
  if (step.row) {
    step.row.classList.remove("running");
    step.row.classList.toggle("failure", rejected);
    step.outcome.textContent = result || flag;
  }
  if (result) step.body.append(el("p", "trace-step-result", result));
  step.body.append(el("h3", "", "Sonuç"), el("pre", "", JSON.stringify(data.result, null, 2)));
}

function traceDecision(data) {
  const turn = turns.get(data.turn_id);
  if (!turn) return;
  turn.log.events.push({ type: "local_decision", text: data.text });
  const note = el("div", "trace-decision", data.text);
  turn.drawerSteps.append(note);
  if (turn.chatSteps) turn.chatSteps.append(el("div", "chat-step-note", data.text));
  activity.textContent = "İşlem sürüyor…";
  if (traceDialog.open && turn.drawer.open) note.scrollIntoView({ block: "nearest" });
}

function finishTurn(data) {
  const turn = turns.get(data.turn_id);
  if (!turn || turn.complete) return;
  turn.complete = true;
  turn.log.duration_ms = data.duration_ms;
  turnStats(turn);
  if (turn.chat && !turn.mcp && !turn.model) turn.chat.open = false;
}

function recordAnswer(data) {
  const turn = turns.get(data.turn_id);
  if (turn) turn.log.answer = data.text;
}

function exportTrace() {
  const log = { turns: Array.from(turns.values(), (item) => item.log) };
  const blob = new Blob([JSON.stringify(log, null, 2)], { type: "application/json" });
  const link = el("a");
  link.href = URL.createObjectURL(blob);
  link.download = "fantezi-islem-izi.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function showCandidates(players, slot, occupied) {
  const list = el("div", "candidate-list");
  for (const player of players) {
    const card = el("div", "candidate");
    const description = el("div");
    description.append(el("strong", "", player.ad), el("small", "", [player["takım"],
      player.reyting != null ? `${player.reyting} reyting` : null,
      player.fiyat_eur != null ? money.format(player.fiyat_eur) : null].filter(Boolean).join(" · ")));
    if (!player.challenge_havuzu) {
      card.append(description, el("small", "", "Kadroya uygun değil"));
      list.append(card);
      continue;
    }
    const pick = el("button", "button", occupied ? "Değiştir" : "Ekle");
    pick.type = "button";
    pick.dataset.player = player.player_id;
    pick.setAttribute("aria-label", `${player.ad} oyuncusunu kadroya ${occupied ? "yerleştir" : "ekle"}`);
    pick.addEventListener("click", () => send(`${player.ad} kadroya alınsın.`, { action: "select", player_id: player.player_id, slot }));
    card.append(description, pick);
    list.append(card);
  }
  messages.append(list);
  syncButtons();
  latest(messages);
}

function connect(settings) {
  if (socket) socket.close();
  ready = false;
  busy = true;
  failed = false;
  lastSettings = settings;
  if (selected) selectSlot(selected);
  resetInput();
  steps.clear();
  turns.clear();
  currentTurn = null;
  byId("export-trace").disabled = true;
  trace.replaceChildren();
  messages.replaceChildren();
  addMessage("assistant", "Hoş geldin! Sahadaki mevkilerden birini seçerek tek tek transfer yapabilir ya da 'Kadroyu tamamla' ile bütçene en uygun ilk 11'i otomatik kurabilirsin.");
  byId("trace-count").textContent = "0";
  byId("tool-discovery").textContent = "MCP araçları keşfediliyor.";
  byId("session-provider").textContent = "Bağlanıyor";
  activity.textContent = "";
  drawState(null);
  setConnection("Bağlanıyor", false);
  syncButtons();

  const options = new URLSearchParams(settings);
  const client = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/session?${options}`);
  socket = client;
  client.addEventListener("message", ({ data: raw }) => {
    if (socket !== client) return;
    const data = JSON.parse(raw);
    switch (data.event) {
      case "ready":
        ready = true;
        setConnection("MCP bağlı", true);
        byId("session-provider").textContent = data.provider;
        byId("tool-discovery").textContent = `${data.tools.length} araç keşfedildi · İstek ve sonuçları görmek için adımı aç.`;
        break;
      case "state": drawState(data.state); break;
      case "turn_start": startTurn(data); break;
      case "tool_start": startTool(data); break;
      case "tool_end": endTool(data); break;
      case "decision": traceDecision(data); break;
      case "message": recordAnswer(data); addMessage("assistant", data.text); break;
      case "candidates": showCandidates(data.players, data.slot, data.occupied); break;
      case "settings_result":
        recordAnswer(data);
        if (data.ok) {
          challengeDialog.close();
          addMessage("assistant", data.text);
        } else {
          settingsError(data.text);
        }
        break;
      case "startup_error":
        showSettings("start");
        settingsError(data.text);
        break;
      case "finish":
        finishTurn(data);
        busy = false;
        activity.textContent = "";
        syncButtons();
        break;
    }
  });
  client.addEventListener("close", () => {
    if (socket !== client) return;
    failed = true;
    ready = false;
    busy = false;
    setConnection("Bağlantı kesildi", false);
    activity.textContent = "Bağlantı kesildi. Yeni kadro ile tekrar bağlan.";
    if (challengeDialog.open && settingsMode === "edit") settingsError("Bağlantı kesildi. Yeni kadroyla tekrar bağlanabilirsin.");
    syncButtons();
  });
}

function settingsError(text = "") {
  const error = byId("challenge-error");
  error.textContent = text;
  error.hidden = !text;
}

function parseBudget() {
  const digits = challengeBudget.value.replace(/\D/g, "");
  return digits ? Number(digits) : NaN;
}

function formatBudgetInput() {
  const digits = challengeBudget.value.replace(/\D/g, "");
  challengeBudget.value = digits ? Number(digits).toLocaleString("tr-TR") : "";
  previewBudget();
}

function previewBudget() {
  const amount = parseBudget();
  byId("budget-preview").textContent = Number.isSafeInteger(amount) && amount >= 0 ? money.format(amount) : "";
}

function previewFormation() {
  const name = challengeFormation.value;
  byId("challenge-kicker").textContent = `${name} · 11 oyuncu`;
  byId("formation-preview").textContent = `Seçili diziliş: ${name}`;
}

function showSettings(mode) {
  settingsMode = mode;
  challengeBudget.value = Number(lastSettings.budget_eur || 0).toLocaleString("tr-TR");
  challengeFormation.value = lastSettings.formation || activeFormation;
  challengeFormation.disabled = mode === "edit";
  byId("challenge-title").textContent = mode === "new" ? "Yeni challenge" : "Challenge ayarları";
  byId("challenge-description").textContent = mode === "edit" ? "Bütçe mevcut kadroya uygulanır." : mode === "new" ?
    "Yeni bütçe ve dizilişle boş bir saha açılır." : "Bütçeni ve taktik dizilişini seç; belirlediğin bütçe içinde Süper Lig oyuncularından 11 kişilik kadronu kur.";
  byId("challenge-cancel").hidden = mode === "start";
  byId("challenge-confirm").textContent = mode === "edit" ? "Ayarları kaydet" : "Sahaya geç";
  settingsError();
  previewBudget();
  previewFormation();
  if (!challengeDialog.open) challengeDialog.showModal();
  syncButtons();
}

composer.addEventListener("submit", (event) => { event.preventDefault(); send(input.value); });
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(110, input.scrollHeight)}px`;
  syncButtons();
});
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    send(input.value);
  }
});
document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => send(button.dataset.prompt, { action: button.dataset.action }));
});
byId("open-trace").addEventListener("click", () => openTrace());
byId("export-trace").addEventListener("click", exportTrace);
byId("close-trace").addEventListener("click", () => traceDialog.close());
traceDialog.addEventListener("click", (event) => {
  if (event.target === traceDialog && event.clientX < traceDialog.getBoundingClientRect().left) traceDialog.close();
});
challengeBudget.addEventListener("input", formatBudgetInput);
byId("reset").addEventListener("click", () => showSettings("new"));
byId("settings").addEventListener("click", () => showSettings("edit"));
byId("challenge-cancel").addEventListener("click", () => challengeDialog.close());
challengeDialog.addEventListener("cancel", (event) => {
  if (settingsMode === "start" || busy && settingsMode === "edit") event.preventDefault();
});
challengeFormation.addEventListener("change", previewFormation);
challengeForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const settings = { budget_eur: parseBudget(), min_rating: 0,
    target_average: 0, formation: challengeFormation.value };
  if (!Number.isSafeInteger(settings.budget_eur) || settings.budget_eur < 0) {
    settingsError("Bütçeyi sıfır veya pozitif bir tam avro tutarı olarak gir.");
    return;
  }
  if (settingsMode === "edit") {
    if (!ready || busy || socket.readyState !== WebSocket.OPEN) return;
    busy = true;
    settingsError();
    syncButtons();
    socket.send(JSON.stringify({ action: "settings", settings }));
  } else {
    challengeDialog.close();
    connect(settings);
  }
});

buildPitch();
setConnection("Oturum bekliyor", false);
showSettings("start");

function renderSquadCanvas() {
  const canvas = document.createElement("canvas");
  canvas.width = 900;
  canvas.height = 1220;
  const ctx = canvas.getContext("2d");

  // Background gradient
  const bg = ctx.createLinearGradient(0, 0, 0, 1220);
  bg.addColorStop(0, "#0b110c");
  bg.addColorStop(1, "#131f15");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 900, 1220);

  // Header
  ctx.fillStyle = "#d4ee78";
  ctx.font = "700 16px 'Segoe UI', system-ui, sans-serif";
  ctx.fillText("SÜPER LİG AKILLI KADRO MÜHENDİSİ", 48, 52);

  ctx.fillStyle = "#eef3ee";
  ctx.font = "700 34px 'Segoe UI', system-ui, sans-serif";
  ctx.fillText("İlk 11 Kadrosu", 48, 94);

  // Formation pill (top right)
  ctx.fillStyle = "#d4ee78";
  ctx.beginPath();
  ctx.roundRect(712, 46, 140, 44, 22);
  ctx.fill();
  ctx.fillStyle = "#101711";
  ctx.font = "700 20px 'Segoe UI', system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(activeFormation, 782, 68);
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";

  // Stats cards
  const slots = currentState?.yuvalar || {};
  const filledCount = Object.values(slots).filter((p) => p?.player_id).length;
  const avg = currentState?.ortalama ? decimal.format(currentState.ortalama) : "—";
  const rem = currentState ? money.format(currentState["kalan_eur"]) : "—";
  const stats = [
    ["KADRO", `${filledCount} / 11`],
    ["ORT. REYTİNG", avg],
    ["KALAN BÜTÇE", rem],
  ];
  stats.forEach(([label, val], i) => {
    const sx = 48 + i * 272;
    ctx.fillStyle = "#172219";
    ctx.strokeStyle = "#2d3f30";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(sx, 114, 258, 58, 10);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "#8fa391";
    ctx.font = "600 12px 'Segoe UI', system-ui, sans-serif";
    ctx.fillText(label, sx + 16, 135);
    ctx.fillStyle = "#eef3ee";
    ctx.font = "700 19px 'Segoe UI', system-ui, sans-serif";
    ctx.fillText(val, sx + 16, 160);
  });

  // Pitch with grass stripes
  const px = 48, py = 192, pw = 804, ph = 976;
  ctx.save();
  ctx.beginPath();
  ctx.roundRect(px, py, pw, ph, 18);
  ctx.clip();
  const stripeH = ph / 10;
  for (let i = 0; i < 10; i++) {
    ctx.fillStyle = i % 2 === 0 ? "#182d1c" : "#1c3420";
    ctx.fillRect(px, py + i * stripeH, pw, stripeH + 1);
  }
  ctx.restore();

  ctx.strokeStyle = "#48694d";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.roundRect(px, py, pw, ph, 18);
  ctx.stroke();

  // Pitch lines
  ctx.strokeStyle = "rgba(212, 238, 120, 0.3)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(px, py + ph / 2);
  ctx.lineTo(px + pw, py + ph / 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(px + pw / 2, py + ph / 2, 74, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(px + pw / 2, py + ph / 2, 4, 0, Math.PI * 2);
  ctx.fillStyle = "rgba(212, 238, 120, 0.5)";
  ctx.fill();
  ctx.strokeRect(px + pw * 0.24, py, pw * 0.52, 126);
  ctx.strokeRect(px + pw * 0.24, py + ph - 126, pw * 0.52, 126);
  ctx.strokeRect(px + pw * 0.37, py, pw * 0.26, 48);
  ctx.strokeRect(px + pw * 0.37, py + ph - 48, pw * 0.26, 48);

  // Players
  for (const [key, [xPct, yPct, position]] of Object.entries(layout)) {
    const player = slots[key];
    const cx = px + (pw * xPct) / 100;
    const cy = py + (ph * yPct) / 100;
    const filled = Boolean(player?.player_id);

    ctx.save();
    ctx.shadowColor = "rgba(0, 0, 0, 0.45)";
    ctx.shadowBlur = 12;
    ctx.fillStyle = filled ? "#d4ee78" : "#253427";
    ctx.beginPath();
    ctx.arc(cx, cy, 28, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.strokeStyle = filled ? "#101711" : "#48694d";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(cx, cy, 28, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = filled ? "#101711" : "#a6b5a7";
    ctx.font = "700 20px 'Segoe UI', system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(filled ? String(player.reyting ?? "—") : (markers[key] || key), cx, cy);

    const label = player?.ad || position;
    const sub = filled ? `${position}${player.kulup ? " · " + player.kulup : ""}` : "Boş yuva";
    ctx.font = "600 14px 'Segoe UI', system-ui, sans-serif";
    const tw = Math.min(200, Math.max(ctx.measureText(label).width, 90) + 24);
    ctx.fillStyle = "rgba(11, 17, 12, 0.88)";
    ctx.beginPath();
    ctx.roundRect(cx - tw / 2, cy + 34, tw, 40, 8);
    ctx.fill();

    ctx.fillStyle = "#eef3ee";
    ctx.fillText(label, cx, cy + 48, 186);
    ctx.fillStyle = "#9ab09c";
    ctx.font = "500 11px 'Segoe UI', system-ui, sans-serif";
    ctx.fillText(sub, cx, cy + 64, 186);
  }
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";
  return canvas;
}

byId("download-squad").addEventListener("click", () => {
  const canvas = renderSquadCanvas();
  const link = document.createElement("a");
  link.download = `kadro-${activeFormation}.png`;
  link.href = canvas.toDataURL("image/png");
  link.click();
});

byId("share-squad").addEventListener("click", async () => {
  const btn = byId("share-squad");
  const canvas = renderSquadCanvas();
  const slots = currentState?.yuvalar || {};
  const lines = Object.entries(layout).map(([key, [, , pos]]) => `${pos}: ${slots[key]?.ad || "Boş"}`);
  const text = `Süper Lig Akıllı Kadro Mühendisi (${activeFormation})\n` + lines.join("\n");

  try {
    if (navigator.share) {
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/png"));
      const file = new File([blob], `kadro-${activeFormation}.png`, { type: "image/png" });
      if (navigator.canShare?.({ files: [file] })) {
        await navigator.share({ title: `Kadrom (${activeFormation})`, text, files: [file] });
        return;
      }
      await navigator.share({ title: `Kadrom (${activeFormation})`, text });
      return;
    }
  } catch {
    return;
  }
  await navigator.clipboard.writeText(text);
  const old = btn.textContent;
  btn.textContent = "Kopyalandı!";
  setTimeout(() => { btn.textContent = old; }, 1800);
});
