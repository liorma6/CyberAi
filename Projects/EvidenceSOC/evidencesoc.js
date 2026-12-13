"use strict";

const $ = id => document.getElementById(id);
const PAGE_SIZE = 6;
const state = {rows: [], byId: new Map(), filter: "all", page: 0, current: null,
  detail: null, baseline: null, view: "trail", event: null, storage: "", notes: {},
  reviews: new Map(), pending: new Set(), errors: new Map(), version: 0};
const decisions = ["Escalate", "Monitor", "Close"];
const label = n => "FILE " + String(n).padStart(3, "0");
const time = iso => new Date(iso).toISOString().slice(11, 19);
const date = iso => new Intl.DateTimeFormat("en-GB", {day: "2-digit", month: "short",
  year: "numeric", timeZone: "UTC"}).format(new Date(iso));
const el = (tag, cls = "", content) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (content != null) node.textContent = content;
  return node;
};
function button(text, cls, action) {
  const node = el("button", cls, text);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}
async function api(path, options) {
  const url = new URL(path, location.origin);
  const dataset = new URLSearchParams(location.search).get("dataset");
  if (dataset) url.searchParams.set("dataset", dataset);
  const resp = await fetch(url, options);
  const body = await resp.json();
  if (!resp.ok) throw new Error(body.error || "Request failed.");
  return body;
}
function announce(text) { $("announce").textContent = text; }
function note() {
  return state.notes[state.current] ??= {pins: [], decision: "", reason: "", filed: false};
}
function persist() {
  try {
    localStorage.setItem(state.storage + state.current, JSON.stringify(note()));
    return true;
  } catch {
    announce("Browser storage is unavailable. Changes last for this session.");
    return false;
  }
}
function readNotes() {
  try {
    for (const id of state.byId.keys()) {
      const item = JSON.parse(localStorage.getItem(state.storage + id) || "null");
      if (item && Array.isArray(item.pins)) {
        state.notes[id] = {pins: [...new Set(item.pins.filter(x => typeof x === "string"))],
          decision: decisions.includes(item.decision) ? item.decision : "",
          recommendationReviews: Array.isArray(item.recommendationReviews) ? item.recommendationReviews.filter(r =>
            r && responses.includes(r.response) && typeof r.text === "string" && Array.isArray(r.evidence)) : [],
          reason: typeof item.reason === "string" ? item.reason : "", filed: item.filed === true};
      }
    }
  } catch { announce("Saved assessments could not be loaded."); }
}
function filtered() {
  const query = $("search").value.trim().toLowerCase();
  return state.rows.filter(row => {
    const filed = Boolean(state.notes[row.case_id]?.filed);
    const status = state.filter === "all" || (state.filter === "filed") === filed;
    return status && [label(row.number), row.case_id, row.title, ...row.accounts, ...row.source_ips,
      ...row.rules, ...row.technique_candidates].join(" ").toLowerCase().includes(query);
  });
}
function renderQueue() {
  const items = filtered();
  const pages = Math.ceil(items.length / PAGE_SIZE);
  state.page = Math.max(0, Math.min(state.page, pages - 1));
  const list = $("case-list");
  list.replaceChildren();
  for (const row of items.slice(state.page * PAGE_SIZE, (state.page + 1) * PAGE_SIZE)) {
    const node = button("", "case-item", () => {
      if (state.current !== row.case_id) location.hash = row.case_id;
      setQueue(false);
    });
    node.setAttribute("aria-current", String(state.current === row.case_id));
    const meta = el("span", "queue-meta");
    meta.append(el("span", "", label(row.number)), el("span", state.notes[row.case_id]?.filed ? "filed" : "",
      state.notes[row.case_id]?.filed ? "FILED" : time(row.first_trigger_utc).slice(0, 5) + " UTC"));
    node.append(meta, el("span", "case-title", row.title),
      el("span", "case-sub", row.accounts[0] + (row.accounts.length > 1 ? " +" + (row.accounts.length - 1) : "") + "  /  " + row.source_ips[0]));
    list.append(node);
  }
  if (!items.length) list.append(el("p", "empty", state.filter === "filed" && !$("search").value ? "Filed assessments appear here." : "No cases match this filter."));
  $("page-info").textContent = pages ? (state.page + 1) + " / " + pages : "0 cases";
  $("previous").disabled = state.page === 0;
  $("next").disabled = state.page + 1 >= pages;
  $("total-filed").textContent = Object.values(state.notes).filter(x => x.filed).length;
  for (const node of document.querySelectorAll("[data-filter]")) node.setAttribute("aria-pressed", String(node.dataset.filter === state.filter));
}
function setQueue(open) {
  document.querySelector(".queue").classList.toggle("expanded", open);
  $("queue-toggle").setAttribute("aria-expanded", String(open));
  $("queue-toggle").textContent = open ? "Hide queue" : "Browse cases";
}
function renderHeader() {
  const row = state.byId.get(state.current), data = state.detail;
  const top = el("div", "file-top");
  top.append(el("span", "folio", "DOSSIER  /  " + label(row.number)), el("span", "stamp", note().filed ? "Assessment filed" : "Open case"));
  const info = el("div", "meta");
  info.append(el("strong", "", date(row.first_trigger_utc)), el("span", "", data.accounts.join(", ")),
    el("span", "", data.source_ips.join(", ")), el("span", "", data.trigger_count + (data.trigger_count === 1 ? " trigger" : " triggers")));
  $("case-header").replaceChildren(top, el("h2", "", row.title), info);
}
function showView(view) {
  state.view = view;
  for (const b of document.querySelectorAll("[data-view]")) b.setAttribute("aria-pressed", String(b.dataset.view === view));
  $("pin-count").textContent = note().pins.length ? "(" + note().pins.length + ")" : "";
  if (view === "trail") renderTrail();
  if (view === "brief") renderReview();
  if (view === "assess") renderAssessment();
}
function openSource(id, focus = true) {
  if (!Object.hasOwn(state.detail.sources, id)) return;
  state.event = id;
  showView("trail");
  if (focus) document.querySelector(".source h3").focus();
}
function fileRef(id) {
  const source = state.detail.sources[id];
  return source.file + ":" + source.line;
}
function reference(id) {
  const node = button(fileRef(id), "pinref", () => openSource(id));
  node.title = id;
  return node;
}
function renderSource() {
  const id = state.event, record = state.detail.sources[id];
  const box = el("aside", "source");
  box.setAttribute("aria-label", "Source record");
  const title = el("h3", "", "Original record");
  title.tabIndex = -1;
  const pinned = note().pins.includes(id);
  const pin = button(pinned ? "Unpin evidence" : "Pin evidence", "action", () => {
    const draft = note();
    draft.pins = pinned ? draft.pins.filter(x => x !== id) : [...draft.pins, id];
    persist();
    showView("trail");
    document.querySelector(".source button").focus();
    announce(pinned ? "Evidence unpinned." : "Evidence pinned to the assessment.");
  });
  pin.setAttribute("aria-pressed", String(pinned));
  pin.disabled = note().filed;
  if (pin.disabled) pin.textContent = pinned ? "Filed with assessment" : "Assessment filed";
  box.append(el("div", "source-label", "Source inspector"), title, el("div", "filepath", fileRef(id)),
    el("pre", "", JSON.stringify(record.raw, null, 2)), pin);
  return box;
}
function renderTrail() {
  const data = state.detail;
  const grid = el("div", "trail-grid"), left = el("section"), head = el("div", "section-line");
  head.append(el("h3", "section-heading", "Event timeline"), el("span", "legend", data.timeline.length + " records"));
  const events = el("div", "events");
  const triggers = new Set(data.findings.map(f => f.trigger_id));
  for (const id of data.timeline) {
    const raw = data.sources[id].raw, name = el("span", "event-name");
    name.append(el("span", "", raw.outcome === "success" ? "Sign-in accepted" : "Sign-in failed"));
    if (triggers.has(id)) name.append(el("span", "kind", "TRIGGER"));
    const entry = button("", "event", () => openSource(id));
    entry.setAttribute("aria-pressed", String(id === state.event));
    entry.append(el("span", "dot " + raw.outcome), el("time", "", time(raw.time)), name);
    events.append(entry);
  }
  left.append(head, events);
  const signals = el("div", "signals");
  signals.append(el("h3", "section-heading", "Detection signals"));
  const finding = data.findings.find(f => f.trigger_id === state.event);
  if (finding) {
    for (const hit of finding.rule_hits) {
      const row = el("div", "signal-row");
      row.append(el("b", "", hit.rule), document.createTextNode(data.rule_definitions[hit.rule]));
      signals.append(row);
    }
    const m = finding.model;
    signals.append(el("p", "small", "Isolation Forest scored " + m.score.toFixed(4) + " against a threshold of " + m.threshold.toFixed(4) + "."));
    if (finding.attack_candidates.length) signals.append(el("p", "small", "ATT&CK candidates · " + finding.attack_candidates.map(x => x.technique_id).join(", ")));
  } else {
    signals.append(el("p", "small", "Supporting record. Select a trigger to inspect its detection signals."));
  }
  left.append(signals); grid.append(left, renderSource()); $("panel").replaceChildren(grid);
}
function reviewSection(title) {
  const sec = el("section", "review-section");
  sec.append(el("h4", "", title));
  return sec;
}
// Compare the fields the analyst can read or open, in their displayed order.
const briefingSections = [
  ["facts", "Observed facts", ["text", "signal", "event_ids"]],
  ["hypotheses", "Working hypotheses", ["technique_id", "name", "reason", "alternative", "trigger_id"]],
  ["missing_information", "Missing information", ["text", "trigger_id"]],
  ["recommended_checks", "Recommended check", ["text", "trigger_id"]]
];

function changedBriefingSections(before, after) {
  return briefingSections
    .filter(([key, , fields]) => JSON.stringify(before[key], fields) !== JSON.stringify(after[key], fields))
    .map(([, title]) => title);
}

async function askLlama() {
  const key = state.current;
  if (state.pending.has(key)) return;
  const previous = state.reviews.get(key);
  const displayed = previous || state.baseline;
  state.pending.add(key);
  state.errors.delete(key);
  announce("Llama is reviewing this case.");
  renderReview();
  try {
    const result = await api("/api/cases/" + encodeURIComponent(key) + "/briefing", {method: "POST", headers: {"X-EvidenceSOC": "review"}});
    if (result.review?.case_id !== key || !briefingSections.every(([section]) => Array.isArray(result.review[section]))) {
      throw new Error("The server returned an incomplete briefing for this case.");
    }
    const run = (previous?.run ?? 0) + 1;
    const changed = changedBriefingSections(displayed.review, result.review);
    const comparison = changed.length
      ? "Changes in " + changed.join(", ") + "."
      : previous ? "The briefing matches the previous analysis." : "The briefing matches the template.";
    state.reviews.set(key, {...result, run, status: "Analysis " + run + " complete. " + comparison});
  } catch (error) {
    state.errors.set(key, error.message);
  } finally {
    state.pending.delete(key);
    if (state.current === key && state.view === "brief" && state.detail) {
      renderReview();
      if (!state.errors.has(key)) announce(state.reviews.get(key).status);
    }
  }
}
const recordedStudy = [
  {
    "id": "case-e-51d9170e7544d3e64f6f727a",
    "trigger": "e-9fdcf6ea0ac4a07c32742991",
    "text": "Inspect the identity-provider sign-in and MFA records for the cited time.",
    "fact": "The successful login followed 4 failures for this account and IP in the preceding five minutes.",
    "covered": 3,
    "available": 4,
    "limitation": "The briefing describes the successful sign-in but leaves out the separate forest signal on the preceding failed attempt. Inspect both triggers and ask the owner to confirm the shift."
  },
  {
    "id": "case-e-3ef2c525bad79fa1529954a6",
    "trigger": "e-b7dfc38cf36397c02b220ef0",
    "text": "Inspect the identity-provider sign-in and MFA records for the cited time.",
    "fact": "The failed login followed 4 failures for this account and IP in the preceding five minutes.",
    "covered": 3,
    "available": 5,
    "limitation": "The two scores refer to separate failed attempts. Checking the provider for one timestamp leaves the other attempt unresolved. Compare both source records before attributing them to one person."
  },
  {
    "id": "case-e-51e6361009f7689877ab5595",
    "trigger": "e-225d3bc8a2e3bca4d4b07d7e",
    "text": "Inspect the identity-provider sign-in and MFA records for the cited time.",
    "fact": "The failed login followed 4 failures for this account and IP in the preceding five minutes.",
    "covered": 3,
    "available": 9,
    "limitation": "Three of nine available signals appear in the briefing. A provider check on the selected event leaves the other triggers unexamined. Review the full timeline before deciding case scope."
  }
];
const responses = [
  "Agree — approve the proposed check",
  "Disagree — reject the proposed check",
  "Challenge — request independent evidence",
  "Defer — decide after a pending verification",
  "Escalate — request a second analyst’s judgment"
];

function reviewHistory(container) {
  const entries = note().recommendationReviews || [];
  if (!entries.length) return;
  const section = reviewSection("Analyst decisions on recommendations");
  for (const entry of entries.slice().reverse()) {
    const item = el("details");
    item.append(el("summary", "", entry.response + " · " + entry.date),
      el("p", "small", entry.source), el("p", "", entry.text), el("p", "", entry.reason));
    for (const id of entry.evidence) if (Object.hasOwn(state.detail.sources, id)) item.append(reference(id));
    section.append(item);
  }
  container.append(section);
}

function recommendationForm(container, check, source) {
  const form = el("form", "assessment"), select = el("select"), reason = el("textarea");
  select.required = true;
  const placeholder = el("option", "", "Choose your response");
  placeholder.value = ""; select.append(placeholder);
  for (const choice of responses) select.append(el("option", "", choice));
  reason.required = true;
  const responseLabel = el("label", "", "Your response to this recommendation");
  const reasonLabel = el("label", "", "Why? Identify supporting or conflicting evidence, or what is missing.");
  responseLabel.append(select); reasonLabel.append(reason);
  const evidence = el("fieldset");
  evidence.append(el("legend", "", "Evidence you reviewed"));
  const ids = [...new Set([check.trigger_id, ...note().pins])];
  for (const id of ids) {
    if (!Object.hasOwn(state.detail.sources, id)) continue;
    const input = el("input"); input.type = "checkbox"; input.value = id;
    const label = el("label"); label.append(input, document.createTextNode(" " + fileRef(id)));
    evidence.append(label, reference(id));
  }
  const save = el("button", "action", "Record response"); save.type = "submit";
  const status = el("p","small"); status.setAttribute("role","status");
  form.append(responseLabel, reasonLabel, evidence, save, status);
  form.addEventListener("submit", event => {
    event.preventDefault();
    const evidenceIds = Array.from(evidence.querySelectorAll("input:checked"), input => input.value);
    if (!select.value || !reason.value.trim() || !evidenceIds.length) {
      status.textContent = "Choose a response, explain it and select a reviewed record."; return;
    }
    (note().recommendationReviews ??= []).push({source, text:check.text, trigger:check.trigger_id,
      response:select.value, reason:reason.value.trim(), evidence:evidenceIds, date:new Date().toISOString()});
    const saved = persist();
    showView(state.view); announce(saved ? "Recommendation response recorded." : "Response recorded for this session.");
  });
  if (!note().filed) container.append(form);
  else container.append(el("p","small","Reopen the filed assessment to record a response."));
}

const archivedChecks = {
  "case-e-79fb464e10cff03f69f0517b": [
    {
      "trigger_id": "e-79fb464e10cff03f69f0517b",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-3ee373b4e88859ddc5dd5f8b": [
    {
      "trigger_id": "e-3ee373b4e88859ddc5dd5f8b",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-b21352aeaeeaa345cb9bb441": [
    {
      "trigger_id": "e-b21352aeaeeaa345cb9bb441",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-dc14124d7fb7b91dd65d7815": [
    {
      "trigger_id": "e-dc14124d7fb7b91dd65d7815",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-61b0d81fb60c498a61d9e4fe": [
    {
      "trigger_id": "e-61b0d81fb60c498a61d9e4fe",
      "check": "shift",
      "text": "Compare the UTC time with the user's approved shift and time zone."
    }
  ],
  "case-e-51d9170e7544d3e64f6f727a": [
    {
      "trigger_id": "e-9fdcf6ea0ac4a07c32742991",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-bc6037889442ae6b5b330f17": [
    {
      "trigger_id": "e-bc6037889442ae6b5b330f17",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-59dd9452694e69c370709b65": [
    {
      "trigger_id": "e-59dd9452694e69c370709b65",
      "check": "gateway",
      "text": "Check whether these accounts used an approved shared gateway."
    }
  ],
  "case-e-82e301f023aa2c568f01af8f": [
    {
      "trigger_id": "e-82e301f023aa2c568f01af8f",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-28f8344e21e5eed2a2ee459d": [
    {
      "trigger_id": "e-28f8344e21e5eed2a2ee459d",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-17f4f88cddfe9121c37b2471": [
    {
      "trigger_id": "e-17f4f88cddfe9121c37b2471",
      "check": "travel",
      "text": "Compare the sign-in with approved travel and device enrollment."
    }
  ],
  "case-e-47a99b306b57abeceacf6180": [
    {
      "trigger_id": "e-47a99b306b57abeceacf6180",
      "check": "shift",
      "text": "Compare the UTC time with the user's approved shift and time zone."
    }
  ],
  "case-e-53c00a596c0703795907f268": [
    {
      "trigger_id": "e-53c00a596c0703795907f268",
      "check": "shift",
      "text": "Compare the UTC time with the user's approved shift and time zone."
    }
  ],
  "case-e-459dcfb50fba42444827075f": [
    {
      "trigger_id": "e-459dcfb50fba42444827075f",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-35f856e89acf760b68778ecb": [
    {
      "trigger_id": "e-35f856e89acf760b68778ecb",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-27c1445c4d8ce2794d80c50f": [
    {
      "trigger_id": "e-27c1445c4d8ce2794d80c50f",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-3ef2c525bad79fa1529954a6": [
    {
      "trigger_id": "e-b7dfc38cf36397c02b220ef0",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-0b563fd85d6f7fb7187cc428": [
    {
      "trigger_id": "e-0b563fd85d6f7fb7187cc428",
      "check": "shift",
      "text": "Compare the UTC time with the user's approved shift and time zone."
    }
  ],
  "case-e-51e6361009f7689877ab5595": [
    {
      "trigger_id": "e-225d3bc8a2e3bca4d4b07d7e",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ],
  "case-e-c1e08486a39069f493bb52ab": [
    {
      "trigger_id": "e-c1e08486a39069f493bb52ab",
      "check": "provider",
      "text": "Inspect the identity-provider sign-in and MFA records for the cited time."
    }
  ]
};
const reviewerNotes = [
  {
    "assignment": "R1 · F02 · side B",
    "id": "case-e-27c1445c4d8ce2794d80c50f",
    "quote": "its unnecessary duplicate",
    "note": "The reviewer flagged repeated hypothesis and missing-information text. Read the repeated statements once when weighing the evidence."
  },
  {
    "assignment": "R1 · F20 · side B",
    "id": "case-e-51e6361009f7689877ab5595",
    "quote": "mixing the current event (4 prior failures, score 0.654142) with an earlier event in the chain (3 prior failures, score 0.625666)",
    "note": "Match each score to its own login event before interpreting it."
  },
  {
    "assignment": "R2 · F09 · side A",
    "id": "case-e-bc6037889442ae6b5b330f17",
    "quote": "fix Follow-up: Check whether these accounts used an approved shared gateway.",
    "note": "The reviewer proposed a gateway check alongside the recommended identity-provider check."
  }
];

function assessmentRecommendations(container) {
  const section = reviewSection("Review the recommendation");
  const live = state.reviews.get(state.current);
  const originalDataset = state.storage === "evidencesoc:desk:v1:c86e12989abd40d66c2ba17686a046215672887388c223af23d55c7fde15f9df:";
  const archive = originalDataset && archivedChecks[state.current];
  const source = live ? (live.source === "vercel-ai-gateway" ? "Vercel AI Gateway" : "Local Ollama") + " · " + live.model
    : archive ? "Archived local Llama 3.1 8B · seed 42" : "Deterministic template";
  section.append(el("p", "small", "Recommendation source · " + source));
  const checks = live ? live.review.recommended_checks : archive || state.baseline.review.recommended_checks;
  for (const check of checks) {
    section.append(el("p", "", check.text), reference(check.trigger_id));
    recommendationForm(section, check, source);
  }
  container.append(section);
}

function showReviewerNotes(container) {
  const section = reviewSection("What the reviewers flagged");
  section.append(el("p", "small", "Study 61df75cbb7a786f1 · Two reviewers each compared 20 cases. These excerpts come from their submitted forms. The study key identifies each selected output as local Llama."));
  for (const row of reviewerNotes) {
    section.append(el("h4", "subhead", row.assignment), el("p", "small", row.id),
      el("blockquote", "", row.quote), el("p", "", row.note));
  }
  container.append(section);
}

function recordedExamples(container) {
  const panel = el("details");
  panel.append(el("summary", "", "Recorded Llama reviews · 3 cases with incomplete coverage"),
    el("p","small","Local Llama 3.1 8B · seed 42 · archived outputs. Each next check below is quoted. The limitations are retrospective analysis."));
  for (const sample of recordedStudy) {
    const section = reviewSection("Recorded case · " + sample.id);
    section.append(el("p","",sample.fact), el("p","","Llama recommended: " + sample.text),
      el("p","small","Evidence coverage: " + sample.covered + " of " + sample.available + " available signals."),
      el("p","","Review finding: " + sample.limitation));
    if (state.storage === "evidencesoc:desk:v1:c86e12989abd40d66c2ba17686a046215672887388c223af23d55c7fde15f9df:" && state.byId.has(sample.id)) {
      if (sample.id === state.current) {
        section.append(reference(sample.trigger));
        recommendationForm(section, {trigger_id:sample.trigger,text:sample.text}, "Archived local Llama 3.1 8B · seed 42");
      } else section.append(button("Open this investigation", "secondary", () => {location.hash = sample.id;}));
    }
    panel.append(section);
  }
  const archive = el("a","","Download original measurements (briefings.json)");
  archive.href = "https://github.com/liorma6/CyberAi/raw/0e955e4d5982f20be0143269d26abe00dbc738bd/Projects/EvidenceSOC/stage7-measurements.zip";
  panel.append(archive); container.append(panel);
}

function renderReview() {
  const key = state.current, live = state.reviews.get(key);
  const pending = state.pending.has(key);
  const chosen = live || state.baseline, r = chosen.review;
  const wrap = el("div", "review"), head = el("div", "review-head"), controls = el("div", "review-controls");
  const ask = button(pending ? "Llama is reviewing…" : live ? "Regenerate briefing" : state.cloud ? "Ask cloud Llama" : "Ask local Llama", "action", askLlama);
  ask.disabled = pending;
  if (live) {
    const template = button("Use template", "secondary", () => {
      state.reviews.delete(key); state.errors.delete(key); renderReview();
    });
    template.disabled = pending;
    controls.append(template);
  }
  controls.append(ask); head.append(el("h3", "section-heading", "Analyst briefing"), controls); wrap.append(head);
  const source = live ? (live.source === "vercel-ai-gateway" ? "Vercel AI Gateway" : "Local Ollama") + " · " + live.model + " · " + live.metrics.wall_seconds + " s" : "Source · deterministic template";
  wrap.append(el("p", "small", source));
  if (state.errors.has(key)) {
    const fallback = live ? "Showing the previous briefing." : "Showing the template.";
    const error = el("p", "error", "Analysis failed. " + fallback + " " + state.errors.get(key));
    error.setAttribute("role", "alert");
    wrap.append(error);
  } else if (live && !pending) {
    wrap.append(el("p", "note", live.status));
  }
  const facts = reviewSection("Observed facts");
  const available = new Set();
  for (const f of state.detail.findings) {
    available.add(f.trigger_id + "/forest");
    for (const hit of f.rule_hits) available.add(f.trigger_id + "/" + hit.rule);
  }
  const shown = new Set(r.facts.map(f => f.trigger_id + "/" + f.signal).filter(k => available.has(k)));
  const guidance = shown.size < available.size ? " Review the remaining observations in Evidence trail." : "";
  facts.append(el("p", "note", "This briefing covers " + shown.size + " of " + available.size + " detector observations." + guidance));
  for (const fact of r.facts) {
    const trigger = state.detail.sources[fact.trigger_id];
    if (trigger) {
      const line = el("div", "meta");
      line.append(reference(fact.trigger_id), el("strong", "", time(trigger.raw.time) + " UTC · " + trigger.raw.outcome + " · " + fact.signal));
      facts.append(line);
    }
    facts.append(el("p", "", fact.text));
    const details = el("details"), refs = el("div", "ref-list");
    details.append(el("summary", "", fact.event_ids.length + " source records · " + fact.signal));
    for (const id of fact.event_ids) refs.append(reference(id));
    details.append(refs); facts.append(details);
  }
  wrap.append(facts);
  const hyp = reviewSection("Working hypotheses");
  if (!r.hypotheses.length) hyp.append(el("p", "small", "No ATT&CK technique is supported by this selection."));
  for (const h of r.hypotheses) {
    hyp.append(el("p", "", h.technique_id + " · " + h.name + " (candidate)"), el("p", "small", h.reason + " Alternative: " + h.alternative), reference(h.trigger_id));
  }
  wrap.append(hyp);
  for (const [title, items] of [["Missing information",r.missing_information],["Recommended check",r.recommended_checks]]) {
    const sec = reviewSection(title);
    for (const item of items) {
      sec.append(el("p", "", item.text), reference(item.trigger_id));
      if (live && title === "Recommended check" && !pending) recommendationForm(sec, item, source);
    }
    wrap.append(sec);
  }
  showReviewerNotes(wrap); recordedExamples(wrap); reviewHistory(wrap);
  $("panel").replaceChildren(wrap);
}
function renderAssessment() {
  const draft = note(), wrap = el("div", "assessment"), pins = el("ul", "pins");
  wrap.append(el("h3", "section-heading", draft.filed ? "Filed assessment" : "Analyst assessment"),
    el("p", "secondary-text", "Anchor your decision to a source record. Assessments are saved in this browser."),
    el("h4", "subhead", "Pinned evidence"));
  for (const id of draft.pins) {
    const row = el("li"); row.append(reference(id)); pins.append(row);
  }
  wrap.append(draft.pins.length ? pins : el("p", "small", "Pin a record from the evidence trail to file this case."));
  assessmentRecommendations(wrap);
  const form = el("form"), decision = el("select"), reason = el("textarea");
  decision.id = "decision"; decision.required = true;
  for (const text of ["Choose a disposition", ...decisions]) {
    const opt = el("option", "", text); opt.value = decisions.includes(text) ? text : ""; decision.append(opt);
  }
  decision.value = draft.decision; decision.disabled = draft.filed;
  reason.id = "rationale"; reason.value = draft.reason; reason.required = true; reason.readOnly = draft.filed;
  reason.placeholder = "Which observation supports your decision?";
  const dl = el("label", "", "Disposition"), rl = el("label", "", "Reasoning"); dl.htmlFor = decision.id; rl.htmlFor = reason.id;
  const actions = el("div", "form-actions");
  const status = el("span","small");status.setAttribute("role","status");
  const save = el("button", draft.filed ? "secondary" : "action", draft.filed ? "Reopen case" : "File assessment");
  save.type = draft.filed ? "button" : "submit";
  function update() {
    if (draft.filed) return;
    draft.reason = reason.value; draft.decision = decision.value;
    save.disabled = !draft.pins.length || !draft.decision || !draft.reason.trim();
  }
  update();
  const saveDraft = () => {update(); status.textContent = persist() ? "Draft saved" : "Session only";};
  decision.addEventListener("change", saveDraft); reason.addEventListener("input", saveDraft);
  function settle(filed) {
    draft.filed = filed; const saved = persist(); renderQueue(); renderHeader(); showView("assess");
    announce((filed ? "Assessment filed." : "Case reopened.") + (saved ? "" : " Saved for this session only."));
  }
  form.addEventListener("submit", event => {event.preventDefault(); if (!save.disabled && !draft.filed) settle(true);});
  if (draft.filed) save.addEventListener("click", () => settle(false));
  actions.append(save,status); form.append(dl,decision,rl,reason,actions); wrap.append(form);
  reviewHistory(wrap);
  showReviewerNotes(wrap);
  if (draft.filed && !draft.recommendationReviews?.length) {
    const review = state.baseline.review;
    const debrief = reviewSection("Case debrief");
    debrief.append(el("p", "small", "Template follow-up for the primary finding"),
      el("p", "", review.recommended_checks[0].text),
      el("p", "small", review.missing_information[0].text), reference(review.primary_trigger_id));
    wrap.append(debrief);
  }
  $("panel").replaceChildren(wrap);
}
async function openCase() {
  const key = location.hash.slice(1) || state.rows[0]?.case_id;
  const version = ++state.version;
  state.current = key; state.detail = null; state.view = "trail";
  $("views").hidden = true; $("panel").replaceChildren();
  const rows = filtered(), index = rows.findIndex(x => x.case_id === key);
  if (index >= 0) state.page = Math.floor(index / PAGE_SIZE);
  renderQueue();
  if (!state.byId.has(key)) {
    $("case-header").replaceChildren(el("p", "empty", state.rows.length ? "Case not found. Choose a file from the queue." : "No cases in this dataset."));
    return;
  }
  $("case-header").replaceChildren(el("p", "loading", "Opening case file…"));
  try {
    const result = await api("/api/cases/" + encodeURIComponent(key));
    if (version !== state.version) return;
    state.detail = result.case; state.baseline = result.baseline;
    state.event = result.baseline.review.primary_trigger_id;
    note().pins = note().pins.filter(id => Object.hasOwn(state.detail.sources, id));
    renderHeader(); $("views").hidden = false; showView("trail");
  } catch (error) {
    if (version !== state.version) return;
    $("case-header").replaceChildren(el("p", "error", error.message), button("Retry case", "secondary", openCase));
  }
}
async function init() {
  try {
    const data = await api("/api/cases");
    state.cloud = data.runtime === "cloud";
    state.rows = data.cases; state.byId = new Map(data.cases.map(row => [row.case_id, row]));
    state.storage = "evidencesoc:desk:v1:" + data.provenance.manifest_sha256 + ":";
    readNotes();
    $("total-cases").textContent = data.cases.length; $("total-triggers").textContent = data.trigger_count;
    $("dataset-label").textContent = "Synthetic dataset / seed " + data.provenance.dataset_seed;
    if (data.cases.length) {
      const start = data.cases[0].first_trigger_utc;
      const end = data.cases.reduce((latest, row) => row.last_trigger_utc > latest ? row.last_trigger_utc : latest, start);
      $("shift-period").textContent = date(start) + " — " + date(end) + "  /  UTC";
    } else {
      $("shift-period").textContent = "No recorded triggers";
    }
    await openCase();
  } catch (error) {
    $("case-header").replaceChildren(el("p", "error", "Could not open the casebook. " + error.message), button("Retry", "secondary", init));
  }
}
for (const b of document.querySelectorAll("[data-view]")) b.addEventListener("click", () => showView(b.dataset.view));
for (const b of document.querySelectorAll("[data-filter]")) b.addEventListener("click", () => {state.filter = b.dataset.filter; state.page = 0; renderQueue();});
$("search").addEventListener("input", () => {state.page = 0; renderQueue();});
$("previous").addEventListener("click", () => {state.page--; renderQueue();});
$("next").addEventListener("click", () => {state.page++; renderQueue();});
$("queue-toggle").addEventListener("click", () => setQueue($("queue-toggle").getAttribute("aria-expanded") !== "true"));
window.addEventListener("hashchange", () => {if (state.storage) openCase();});
document.querySelector(".skip").addEventListener("click", event => {event.preventDefault(); $("workspace").focus();});
$("dataset-zip").addEventListener("change", async event => {
  const input = event.target, file = input.files[0];
  if (!file) return;
  input.disabled = true;
  $("import-status").textContent = "Verifying event streams and building the casebook…";
  try {
    if (file.size > 12 * 1024 * 1024) throw new Error("Choose a dataset ZIP of up to 12 MiB.");
    let path = "/api/import", body = file;
    if (state.cloud && file.size > 4 * 1024 * 1024) {
      const {stageUpload} = await import("/cloud-upload.js");
      body = await stageUpload(file);
      path = "/api/import-staged";
    }
    const result = await api(path, {method: "POST", headers: {"X-EvidenceSOC": "import"}, body});
    const url = new URL("/", location.origin);
    url.searchParams.set("dataset", result.dataset);
    location.assign(url);
  } catch (error) {
    $("import-status").textContent = error.message;
    input.value = "";
    input.disabled = false;
  }
});
init();
