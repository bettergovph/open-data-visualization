"use strict";

const get = (id) => document.getElementById(id);
const number = new Intl.NumberFormat("en-PH");
const rounded = new Intl.NumberFormat("en-PH", { maximumFractionDigits: 2 });
const date = new Intl.DateTimeFormat("en-PH", {
  year: "numeric", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short",
});
const pesos = (amount) => "₱" + number.format(amount);
const short = (amount) => {
  if (amount >= 1e9) return "₱" + rounded.format(amount / 1e9) + "B";
  if (amount >= 1e6) return "₱" + rounded.format(amount / 1e6) + "M";
  return pesos(amount);
};
const signed = (amount) => (amount < 0 ? "−" : amount > 0 ? "+" : "") + pesos(Math.abs(amount));
const normalize = (value) => value.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "");
const pageSize = 25;
const departmentId = "department-of-public-works-and-highways";
const apiBase = "https://budget.bettergov.ph/api/v1/bicam/2027";

let dataset;
let projects;
let byId;
let page = 0;
let reversalRows = [];
let reversalPage = 0;

const dispositions = {
  pending: "Awaiting posting",
  "partly-restored": "Partly restored",
  "house-restored": "Restored to House amount",
  "above-house": "Above House amount",
  unchanged: "No change from Senate",
  reduced: "Below Senate",
};

function node(tag, value, className) {
  const result = document.createElement(tag);
  if (value !== undefined) result.textContent = value;
  if (className) result.className = className;
  return result;
}

function applyDecisions() {
  projects = dataset.rows.map((row) => {
    const decision = dataset.decisions[row.id];
    const bicam = decision?.bicam_php ?? null;
    const change = bicam === null ? null : bicam - row.senate_php;
    const cut = row.house_php - row.senate_php;
    let outcome = "pending";
    if (bicam !== null) {
      if (change < 0) outcome = "reduced";
      else if (change === 0) outcome = "unchanged";
      else if (bicam < row.house_php) outcome = "partly-restored";
      else if (bicam === row.house_php) outcome = "house-restored";
      else outcome = "above-house";
    }
    return { ...row, cut, bicam, change, outcome, decision };
  });
  renderOverview();
  renderRegions();
  renderProjects();
}

function aggregate(rows) {
  return rows.reduce((total, row) => {
    total.house += row.house_php;
    total.senate += row.senate_php;
    total.cut += row.cut;
    if (row.change === null) {
      total.pending += 1;
      total.pendingCut += row.cut;
    } else {
      total.posted += 1;
      if (row.change > 0) {
        total.increase += row.change;
        total.raised += 1;
      }
    }
    return total;
  }, { house: 0, senate: 0, cut: 0, pending: 0, pendingCut: 0, posted: 0, increase: 0, raised: 0 });
}

function renderOverview() {
  const stats = aggregate(projects);
  get("decision-date").textContent = "Latest decision timestamp in the BetterGov feed · "
    + (dataset.meta.last_decision_at ? date.format(new Date(dataset.meta.last_decision_at)) : "Unavailable");
  const posting = get("posting-note");
  posting.textContent = dataset.department.posting_delayed
    ? "BetterGov marks DPWH posting as delayed while its encoders reconcile the decisions. Project amounts awaiting posting are shown as dashes."
    : "The table shows posted decisions and carryovers. Project amounts awaiting posting are shown as dashes.";
  get("total-house").textContent = short(stats.house);
  get("total-projects").textContent = number.format(projects.length) + " projects cut or reduced by the Senate";
  get("total-senate").textContent = short(stats.senate);
  get("total-cut").textContent = short(stats.cut) + " below House";
  get("total-restored").textContent = stats.posted ? short(stats.increase) : "None posted";
  get("total-posted").textContent = number.format(stats.raised) + " raised · "
    + number.format(stats.posted) + " with posted amounts";
  get("total-pending").textContent = number.format(stats.pending) + " projects";
  get("pending-value").textContent = short(stats.pendingCut) + " in Senate cuts on pending lines";

  const amounts = dataset.department;
  get("department-note").textContent = "Whole DPWH department, as shown by BetterGov · House "
    + short(amounts.house_php) + " · Senate " + short(amounts.senate_php) + " · Bicam "
    + short(amounts.bicam_php) + ". These department totals cover more than the projects tracked below.";
}

function chartMeasure(label, value, limit, type) {
  const measure = node("div", undefined, "chart-measure");
  const track = node("span", undefined, "chart-track");
  track.setAttribute("aria-hidden", "true");
  const fill = node("span", undefined, "chart-fill " + type);
  fill.style.width = (100 * (value ?? 0) / limit) + "%";
  track.append(fill);
  const text = node("span", value === null ? "Pending" : short(value),
    "chart-value" + (type === "rebound-fill" && value > 0 ? " positive" : ""));
  text.setAttribute("aria-label", label + " · " + (value === null ? "pending" : pesos(value)));
  text.title = text.getAttribute("aria-label");
  measure.append(track, text);
  return measure;
}

function renderRegions() {
  const regions = new Map();
  for (const row of projects) {
    if (!regions.has(row.region)) regions.set(row.region, []);
    regions.get(row.region).push(row);
  }
  const groups = Array.from(regions, ([name, rows]) => ({ name, count: rows.length, ...aggregate(rows) }))
    .sort((a, b) => b.cut - a.cut);
  const max = Math.max(1, ...groups.flatMap((group) => [group.cut, group.increase]));
  get("chart-rows").replaceChildren(...groups.map((group) => {
    const row = node("div", undefined, "chart-row");
    const trigger = node("button", group.name, "chart-region");
    trigger.type = "button";
    trigger.append(node("small", number.format(group.posted) + " / " + number.format(group.count) + " posted"));
    trigger.addEventListener("click", () => {
      get("region").value = group.name;
      resetPage();
      get("projects").scrollIntoView();
    });
    const values = node("div", undefined, "chart-values");
    values.append(chartMeasure("Senate cuts", group.cut, max, "senate-cut-fill"),
      chartMeasure("Posted increases", group.posted ? group.increase : null, max, "rebound-fill"));
    row.append(trigger, values);
    return row;
  }));
}

function externalLink(text, url) {
  const link = node("a", text);
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener";
  return link;
}

function asRow(project) {
  const row = node("tr");
  const title = node("td", project.title, "project-title");
  title.append(node("span", [project.region, project.office, project.subprogram].filter(Boolean).join(" · "), "project-meta"));
  const outcome = node("td", dispositions[project.outcome], project.change > 0 ? "positive" : "");
  if (project.decision?.status === "carried_over") outcome.append(node("small", "Carried over", "project-meta"));
  if (project.decision?.approved_at) {
    outcome.append(node("small", date.format(new Date(project.decision.approved_at)), "project-meta"));
  }
  const links = node("td", undefined, "source-list");
  links.append(externalLink("House PDF", project.house_url),
    externalLink("Senate PDF", project.senate_url),
    externalLink("Live Bicam", dataset.department.url + "?item=" + encodeURIComponent(project.id)));
  row.append(title, node("td", pesos(project.house_php), "amount"),
    node("td", pesos(project.senate_php), "amount"),
    node("td", project.bicam === null ? "—" : pesos(project.bicam), "amount"),
    node("td", project.change === null ? "—" : signed(project.change), project.change > 0 ? "amount positive" : "amount"),
    outcome, links);
  return row;
}

const comparators = {
  increase: (a, b) => (b.change ?? -Infinity) - (a.change ?? -Infinity) || b.cut - a.cut,
  cut: (a, b) => b.cut - a.cut,
  house: (a, b) => b.house_php - a.house_php,
  title: (a, b) => a.title.localeCompare(b.title, "en-PH"),
};

function renderProjects() {
  const region = get("region").value;
  const outcome = get("disposition").value;
  const query = normalize(get("query").value.trim());
  const filtered = projects.filter((row) =>
    (!region || row.region === region) &&
    (!outcome || (outcome === "raised" ? row.change > 0 : row.outcome === outcome)) &&
    (!query || normalize([row.title, row.office, row.program, row.subprogram, row.id].join(" ")).includes(query))
  ).sort(comparators[get("sort").value]);
  const pages = Math.ceil(filtered.length / pageSize);
  page = Math.min(page, Math.max(0, pages - 1));
  const shown = filtered.slice(page * pageSize, (page + 1) * pageSize);
  const stats = aggregate(filtered);
  get("project-status").textContent = shown.length
    ? number.format(filtered.length) + " projects · " + short(stats.cut) + " cut by Senate · "
      + number.format(stats.raised) + " raised in posted decisions"
    : "No projects match these filters.";
  get("project-rows").replaceChildren(...shown.map(asRow));
  get("project-table").hidden = !shown.length;
  get("pagination").hidden = pages <= 1;
  get("previous-page").disabled = page === 0;
  get("next-page").disabled = page + 1 >= pages;
  get("page-number").textContent = "Page " + (page + 1) + " of " + pages;
}

function resetPage() {
  page = 0;
  renderProjects();
}

async function json(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Could not load data");
  return response.json();
}

async function readLiveDecisions(department, meta) {
  const next = new URL(department.api_url);
  if (next.origin !== new URL(apiBase).origin || next.pathname !== new URL(apiBase + "/departments/" + departmentId).pathname) {
    throw new Error("Unexpected DPWH endpoint");
  }
  next.searchParams.set("decided", "true");
  next.searchParams.set("limit", "5000");
  const decisions = Object.create(null);
  const cursors = new Set();
  let count = 0;
  let total;
  let cursor;
  do {
    if (cursor) next.searchParams.set("cursor", cursor);
    const response = await json(next);
    if (response.meta.amounts_built_at !== meta.amounts_built_at ||
        response.meta.last_decision_at !== meta.last_decision_at ||
        response.data.id !== departmentId ||
        response.data.items.offset !== count ||
        response.data.items.returned !== response.data.rows.length) {
      throw new Error("The feed changed during refresh");
    }
    total ??= response.data.items.total;
    if (response.data.items.total !== total) throw new Error("The feed changed during refresh");
    for (const row of response.data.rows) {
      const match = byId.get(row.id);
      if (!match) continue;
      if (!row.approved || !["decided", "carried_over"].includes(row.status) ||
          row.house_php !== match.house_php || row.senate_php !== match.senate_php ||
          !Number.isSafeInteger(row.bicam_php) || row.bicam_php < 0 || decisions[row.id]) {
        throw new Error("Could not verify a posted amount against the comparison");
      }
      decisions[row.id] = { status: row.status, bicam_php: row.bicam_php, approved_at: row.approved_at };
    }
    count += response.data.rows.length;
    cursor = response.next_cursor;
    if (cursor && cursors.has(cursor)) throw new Error("Repeated page in the feed");
    if (cursor) cursors.add(cursor);
  } while (cursor);
  if (count !== total) throw new Error("Incomplete DPWH feed");
  return decisions;
}

async function refresh() {
  const button = get("refresh");
  const feedback = get("refresh-status");
  button.disabled = true;
  feedback.hidden = false;
  feedback.textContent = "Checking BetterGov for newly posted decisions…";
  try {
    const index = await json(apiBase);
    const department = index.data.departments.find(({ id }) => id === departmentId);
    if (!department || index.meta.fiscal_year !== 2027 ||
        index.meta.amounts_built_at !== dataset.meta.amounts_built_at) {
      throw new Error("BetterGov rebuilt the baseline comparison");
    }
    if (Date.parse(index.meta.last_decision_at) < Date.parse(dataset.meta.last_decision_at)) {
      throw new Error("The feed returned an older snapshot");
    }
    const decisions = await readLiveDecisions(department, index.meta);
    dataset = { ...dataset, meta: index.meta, department, decisions };
    applyDecisions();
    feedback.textContent = "Refreshed from BetterGov. "
      + number.format(Object.keys(decisions).length) + " tracked projects have a posted amount.";
  } catch {
    feedback.textContent = "Could not verify a fresh snapshot. The last verified project amounts are still displayed.";
  } finally {
    button.disabled = false;
  }
}


const directionNames = { up: "Senate cut, bicam raised", down: "Senate raised, bicam cut" };
const reversalPageSize = 12;

function budgetLineName(row) {
  const headings = /^(?:Central Office|National Capital Region|Region [IVXLC]+\b|Operations$|REGULAR PROGRAMS$|PROJECT\(S\)$|Locally-Funded Project\(s\)$|MOOE$|CO$|PS$)/i;
  const relevant = row.headings.filter((heading) => !headings.test(heading));
  const title = row.title || relevant.at(-1) || row.headings.at(-1) || row.agency;
  return title;
}

function reversalTableRow(entry) {
  const r = node("tr");
  const title = node("td");
  const link = externalLink(budgetLineName(entry), entry.department_url + "?item=" + encodeURIComponent(entry.id));
  link.className = "reversal-line";
  title.append(link, node("span", [entry.department, entry.agency, entry.class].filter(Boolean).join(" · "), "reversal-details"));
  const status = node("td", directionNames[entry.direction], entry.direction === "up" ? "positive" : "decline");
  const published = entry.status === "decided" ? "Posted decision" : "Carried over";
  status.append(node("small", published + (entry.posting_delayed ? " · Department posting delayed" : ""), "project-meta"));
  r.append(title, node("td", pesos(entry.house_php), "amount"),
    node("td", pesos(entry.senate_php), "amount"), node("td", pesos(entry.bicam_php), "amount"),
    node("td", signed(entry.bicam_php - entry.senate_php),
      "amount " + (entry.direction === "up" ? "positive" : "decline")), status);
  return r;
}

function renderReversals() {
  const direction = get("reversal-direction").value;
  const status = get("reversal-status").value;
  const query = normalize(get("reversal-query").value.trim());
  const filtered = reversalRows.filter((row) =>
    (!direction || row.direction === direction) &&
    (!status || row.status === status) &&
    (!query || normalize([row.department, row.agency, row.title, ...row.headings].join(" ")).includes(query))
  );
  const pages = Math.ceil(filtered.length / reversalPageSize);
  reversalPage = Math.min(reversalPage, Math.max(0, pages - 1));
  const shown = filtered.slice(reversalPage * reversalPageSize, (reversalPage + 1) * reversalPageSize);
  get("reversal-feedback").textContent = filtered.length
    ? number.format(filtered.length) + (filtered.length === 1 ? " budget line" : " budget lines")
    : "No reversals match these filters.";
  get("reversal-rows").replaceChildren(...shown.map(reversalTableRow));
  get("reversal-table").hidden = !shown.length;
  get("reversal-pagination").hidden = pages <= 1;
  get("reversal-previous").disabled = reversalPage === 0;
  get("reversal-next").disabled = reversalPage + 1 >= pages;
  get("reversal-page-number").textContent = "Page " + (reversalPage + 1) + " of " + pages;
}

async function startReversals() {
  try {
    const snapshot = await json(get("budget-reversals").dataset.source);
    reversalRows = snapshot.rows;
    const named = reversalRows.filter(({ status }) => status === "decided");
    const up = named.filter(({ direction }) => direction === "up").length;
    const down = named.length - up;
    get("reversal-snapshot").textContent = "BetterGov snapshot · " + date.format(new Date(snapshot.last_decision_at));
    const summary = get("reversal-summary");
    const upLabel = node("span", number.format(up) + " cut by Senate, raised by bicam", "positive");
    const downLabel = node("span", number.format(down) + " raised by Senate, cut by bicam", "decline");
    summary.replaceChildren(upLabel, document.createTextNode(" · "), downLabel,
      document.createTextNode(" · " + number.format(reversalRows.length - named.length) + " carryovers available"));
    const reset = () => { reversalPage = 0; renderReversals(); };
    get("reversal-query").addEventListener("input", reset);
    for (const id of ["reversal-direction", "reversal-status"]) get(id).addEventListener("change", reset);
    get("reversal-previous").addEventListener("click", () => { reversalPage -= 1; renderReversals(); });
    get("reversal-next").addEventListener("click", () => { reversalPage += 1; renderReversals(); });
    renderReversals();
  } catch {
    get("reversal-feedback").textContent = "Could not load the budget-wide snapshot. Reload to try again.";
  }
}

async function start() {
  try {
    dataset = await json(get("explorer").dataset.source);
    byId = new Map(dataset.rows.map((row) => [row.id, row]));
    const regions = Array.from(new Set(dataset.rows.map((row) => row.region))).sort((a, b) =>
      a.localeCompare(b, "en-PH", { numeric: true }));
    get("region").append(...regions.map((name) => {
      const option = node("option", name);
      option.value = name;
      return option;
    }));
    applyDecisions();
    get("load-status").hidden = true;
    get("explorer").hidden = false;
    if (["#amount-chart", "#projects", "#health-decisions", "#budget-reversals", "#decision-highlights"].includes(location.hash)) {
      get(location.hash.slice(1)).scrollIntoView();
    }
    startReversals();
    get("refresh").addEventListener("click", refresh);
    get("query").addEventListener("input", resetPage);
    for (const id of ["region", "disposition", "sort"]) get(id).addEventListener("change", resetPage);
    get("previous-page").addEventListener("click", () => { page -= 1; renderProjects(); });
    get("next-page").addEventListener("click", () => { page += 1; renderProjects(); });
  } catch (error) {
    get("load-status").textContent = "The project comparison could not be loaded. Reload to try again.";
    console.error(error);
  }
}

start();
