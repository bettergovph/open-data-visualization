"use strict";

const get = (id) => document.getElementById(id);
const pageSize = 25;
const number = new Intl.NumberFormat("en-PH");
const pesos = (value) => "₱" + number.format(value);
const normalized = (text) => text.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
const annexIndex = (project) => Number(project.senate_id.split("-").at(-1));

let dataset;
let proposal;
let component;
let currentPage = 0;
let relatedItems;
let unlinked;
let bicam;

function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

function sourceLink(label, url) {
  const link = element("a", label);
  link.href = url;
  return link;
}

function amountCell(amount, prefix = "") {
  const cell = element("td", amount == null ? "—" : prefix + pesos(amount));
  cell.className = "amount";
  return cell;
}

function namedTrace(item) {
  return bicam?.named[item.register_id];
}

function hasProjectLinks(item) {
  return item.candidate_ids.length > 0 || Boolean(namedTrace(item));
}

function renderNamedTraces() {
  const rows = Object.values(bicam.named).map((trace) => {
    const row = element("tr");
    const title = element("th");
    title.scope = "row";
    const proposalLink = sourceLink(trace.name, "#lacson/" + trace.component_id);
    proposalLink.addEventListener("click", revealProposal);
    title.append(proposalLink);
    const links = element("td");
    links.className = "budget-source-list";
    links.append(sourceLink("Floor transcript", trace.floor_url), sourceLink("House PDF", trace.house_pdf),
      sourceLink("Senate PDF", trace.senate_pdf), sourceLink("Bicam PDF", trace.bicam_pdf));
    row.append(title, amountCell(trace.floor_php, "+"), amountCell(trace.house_php), amountCell(trace.senate_php),
      amountCell(trace.bicam_php), amountCell(trace.senate_php - trace.bicam_php, "−"), links);
    return row;
  });
  get("named-trace-rows").replaceChildren(...rows);
  get("named-trace-table").hidden = false;
}

function readSelection() {
  const [proposalId, componentId] = location.hash.slice(1).split("/");
  const nextProposal = proposalId === "unlinked" ? unlinked
    : dataset.proposals.find((entry) => entry.id === proposalId) ?? dataset.proposals[0];
  const nextComponent = nextProposal.components.find((entry) => entry.id === componentId)
    ?? nextProposal.components[0];
  return { nextProposal, nextComponent };
}

function renderDirectory() {
  const query = normalized(get("proposal-search").value.trim());
  const links = dataset.proposals
    .filter((entry) => normalized(entry.name + " " + entry.title).includes(query)
      || entry.components.some((item) => normalized(item.label + " " + item.agency).includes(query)))
    .map((entry) => {
      const link = element("a");
      link.href = "#" + entry.id;
      if (entry.id === proposal.id) link.setAttribute("aria-current", "true");
      link.append(element("strong", entry.name), element("small", entry.register_count + " floor items"));
      return link;
    });
  get("proposal-list").replaceChildren(...links);
  get("directory-empty").hidden = links.length > 0;
  if (proposal.id === "unlinked") get("unlinked-control").setAttribute("aria-current", "true");
  else get("unlinked-control").removeAttribute("aria-current");
}

function renderProposal() {
  const hasRegister = proposal.id !== "unlinked";
  get("speaker").textContent = proposal.name;
  get("proposal-title").textContent = proposal.title;
  get("proposal-note").textContent = proposal.note;
  const source = get("floor-source");
  const registerSource = get("register-source");
  source.hidden = registerSource.hidden = get("breakdown").hidden = !hasRegister;
  if (!hasRegister) return;
  source.href = proposal.floor_url;
  source.textContent = "Floor video · " + proposal.floor_time;
  registerSource.href = proposal.register_url;
  renderComponents();
}

function renderComponents() {
  const onlyMatches = get("components-filter").value === "matches";
  const rows = proposal.components
    .filter((entry) => !onlyMatches || hasProjectLinks(entry))
    .map((entry) => {
      const row = element("tr");
      const title = element("td");
      const link = element("a", entry.label);
      const agency = element("span", entry.agency + " · " + entry.action);
      agency.className = "project-meta";
      link.className = "component-button";
      link.href = "#" + proposal.id + "/" + entry.id;
      if (entry.id === component.id) {
        row.classList.add("active");
        link.setAttribute("aria-current", "true");
      }
      title.append(link, agency);
      const amountLabel = entry.signal === "Amount disputed" ? "Disputed" : "Unstated";
      const amount = element("td", entry.floor_php == null ? amountLabel : pesos(entry.floor_php));
      const trace = namedTrace(entry);
      const count = element("td", number.format(trace ? 1 : entry.candidate_ids.length));
      amount.className = count.className = "amount";
      row.append(title, amount, element("td", trace ? "Named project and loan" : entry.signal), count);
      return row;
    });
  if (!rows.length) {
    const row = element("tr");
    const cell = element("td", "No floor items with project candidates for this senator.");
    cell.colSpan = 4;
    row.append(cell);
    rows.push(row);
  }
  get("components").replaceChildren(...rows);
}

function projectRow(project) {
  const row = element("tr");
  const title = element("td", project.title);
  title.className = "project-title";
  const code = element("span", project.senate_id);
  code.className = "project-meta";
  title.append(code);
  const links = relatedItems.get(project.senate_id) ?? [];
  if (links.length > 1) {
    const detail = element("details");
    detail.className = "related-links";
    detail.append(element("summary", links.length + " possible floor links"));
    const list = element("ul");
    for (const {entry, item} of links) {
      const li = element("li");
      const link = element("a", entry.name + " · " + item.label);
      link.href = "#" + entry.id + "/" + item.id;
      li.append(link);
      list.append(li);
    }
    detail.append(list);
    title.append(detail);
  }
  const geography = element("td", project.region);
  geography.className = "project-location";
  const office = element("span", project.office);
  office.className = "project-meta";
  geography.append(office);
  const source = element("td");
  source.className = "budget-source-list";
  if (project.house_pdf) source.append(sourceLink("House PDF", project.house_pdf));
  source.append(sourceLink("Senate PDF", project.senate_pdf_url || project.senate_pdf));
  if (project.bicam_pdf) source.append(sourceLink("Bicam PDF", project.bicam_pdf));
  if (project.bicam_php === 0 && project.id) {
    source.append(sourceLink("Bicam comparison", "https://budget.bettergov.ph/bicam/2027/d/department-of-public-works-and-highways?item=" + encodeURIComponent(project.id)));
  }
  row.append(title, geography, amountCell(project.senate_php), amountCell(project.bicam_php), source);
  return row;
}

const comparators = {
  amount: (a, b) => b.senate_php - a.senate_php || annexIndex(a) - annexIndex(b),
  bicam: (a, b) => (b.bicam_php ?? -1) - (a.bicam_php ?? -1) || annexIndex(a) - annexIndex(b),
  annex: (a, b) => annexIndex(a) - annexIndex(b),
  title: (a, b) => a.title.localeCompare(b.title, "en-PH"),
};

function renderProjects() {
  const example = component.example_ids.length > 0 && get("project-view").value === "example";
  const trace = namedTrace(component);
  const ids = example ? component.example_ids : component.candidate_ids;
  const query = normalized(get("project-search").value.trim());
  const pool = trace ? [{...trace, senate_id: trace.id}]
    : ids.map((id) => ({...dataset.projects[id], ...bicam?.projects[id]}));
  const projects = pool
    .filter((row) => normalized(
      [row.title, row.office, row.region, row.senate_id, row.program, row.subprogram].join(" ")
    ).includes(query))
    .sort(comparators[get("project-sort").value]);
  const pages = Math.ceil(projects.length / pageSize);
  currentPage = Math.min(currentPage, Math.max(0, pages - 1));
  const shown = projects.slice(currentPage * pageSize, (currentPage + 1) * pageSize);
  const total = projects.reduce((sum, row) => sum + row.senate_php, 0);

  get("project-controls").hidden = pool.length === 0;
  get("project-table").hidden = shown.length === 0;
  get("project-rows").replaceChildren(...shown.map(projectRow));
  get("pagination").hidden = pages <= 1;
  get("previous-page").disabled = currentPage === 0;
  get("next-page").disabled = currentPage + 1 >= pages;
  get("page-number").textContent = "Page " + (currentPage + 1) + " of " + pages;
  const label = trace ? "named on the floor" : proposal.id === "unlinked" ? "without a candidate link"
    : example ? "in the exact-fit example" : "in the candidate list";
  if (pool.length === 0) {
    get("project-status").textContent = "No project-level candidates available for this component.";
  } else if (shown.length === 0) {
    get("project-status").textContent = "No projects match your search.";
  } else {
    const count = number.format(projects.length) + (projects.length === 1 ? " project" : " projects");
    get("project-status").textContent = count + " " + label + " · " + pesos(total)
      + " in the Senate bill"
      + (bicam ? " · " + pesos(projects.reduce((sum, row) => sum + row.bicam_php, 0)) + " in bicam"
        + " · " + number.format(projects.filter((row) => row.bicam_php > 0).length) + " funded" : "")
      + (query ? " across filtered results" : "");
  }
}

const chartNumber = new Intl.NumberFormat("en-PH", {maximumFractionDigits: 2});
function shortPesos(amount) {
  if (amount >= 1e9) return "₱" + chartNumber.format(amount / 1e9) + "B";
  if (amount >= 1e6) return "₱" + chartNumber.format(amount / 1e6) + "M";
  return pesos(amount);
}

function showCohortSummary() {
  const linkedTotal = Array.from(relatedItems.keys()).reduce(
    (sum, id) => sum + dataset.projects[id].senate_php, 0
  );
  const remainingCount = dataset.cohort_count - relatedItems.size;
  const remainingAmount = dataset.cohort_php - linkedTotal;
  const head = element("div");
  head.className = "cohort-bar-head";
  head.append(element("strong", "Full flagged DPWH cohort"),
    element("span", number.format(dataset.cohort_count) + " projects · " + pesos(dataset.cohort_php)));
  const track = element("div");
  track.className = "cohort-track";
  track.setAttribute("aria-hidden", "true");
  const linked = element("span");
  linked.className = "chart-fill candidate-fill";
  linked.style.width = (100 * linkedTotal / dataset.cohort_php) + "%";
  track.append(linked);
  const summary = element("div");
  summary.className = "cohort-bar-summary";
  summary.append(element("span", relatedItems.size + " with candidate links · " + shortPesos(linkedTotal)));
  const unlinkedButton = element("a", remainingCount + " without a link · " + shortPesos(remainingAmount));
  unlinkedButton.href = "#unlinked";
  unlinkedButton.addEventListener("click", revealProposal);
  summary.append(unlinkedButton);
  get("cohort-bar").replaceChildren(head, track, summary);
}

function revealProposal() {
  requestAnimationFrame(() => { get("explorer").scrollIntoView({block: "start"}); });
}

function chartMeasure(amount, max, label, style, missingText, incomplete = false) {
  const measure = element("div");
  measure.className = "chart-measure";
  const track = element("span");
  track.className = "chart-track";
  track.setAttribute("aria-hidden", "true");
  const fill = element("span");
  fill.className = "chart-fill " + style;
  fill.style.width = (100 * (amount ?? 0) / max) + "%";
  track.append(fill);
  const value = element("span", amount == null ? missingText : shortPesos(amount) + (incomplete ? "*" : ""));
  value.className = "chart-value" + (amount == null ? " missing" : "");
  const exact = label + " · " + (amount == null ? missingText : pesos(amount));
  value.title = exact + (incomplete ? " · some amounts unresolved" : "");
  value.setAttribute("aria-label", value.title);
  measure.append(track, value);
  return measure;
}

function renderAmountChart() {
  const scope = get("amount-scope").value;
  const chartRows = dataset.proposals.map((entry) => {
    const ids = new Set(entry.components.flatMap((item) => item.candidate_ids));
    const candidateTotal = Array.from(ids).reduce((sum, id) => sum + dataset.projects[id].senate_php, 0);
    return {entry, candidateTotal, candidateCount: ids.size, floor: entry.charted_amounts[scope]};
  }).sort((a, b) => (b.floor.php ?? -1) - (a.floor.php ?? -1) || a.entry.name.localeCompare(b.entry.name));
  const max = Math.max(1, ...chartRows.flatMap((row) => [row.floor.php ?? 0, row.candidateTotal]));
  const rows = chartRows.map(({entry, candidateTotal, candidateCount, floor}) => {
    const row = element("div");
    row.className = "chart-row";
    const senator = element("a", entry.name);
    senator.href = "#" + entry.id;
    senator.className = "chart-senator";
    senator.addEventListener("click", revealProposal);
    const values = element("div");
    values.className = "chart-values";
    const floorStatus = floor.disputed ? "Disputed" : floor.items ? "Unstated" : "No item";
    values.append(
      chartMeasure(floor.php, max, "Amounts stated on the floor", "floor-fill", floorStatus, floor.unresolved > 0),
      chartMeasure(candidateCount ? candidateTotal : null, max,
        "Flagged project candidates (" + candidateCount + ")", "candidate-fill", "No link")
    );
    row.append(senator, values);
    return row;
  });
  get("amount-rows").replaceChildren(...rows);
  get("amount-chart-note").textContent =
    "* A stated subtotal with some proposal amounts unresolved. Cuts, realignments and repeated package totals are excluded.";
}

function applySelection() {
  const { nextProposal, nextComponent } = readSelection();
  if (nextProposal === proposal && nextComponent === component) return;
  if (nextProposal !== proposal) get("components-filter").value = "all";
  proposal = nextProposal;
  component = nextComponent;
  renderDirectory();
  renderProposal();
  const trace = namedTrace(component);
  get("projects-title").textContent = trace ? "Named project · " + trace.name : proposal.id === "unlinked" ? component.label
    : "Potential project matches · " + component.label;
  get("component-note").textContent = trace
    ? "The floor request identifies this project by name and loan. The House bill carried " + pesos(trace.house_php)
      + ". The Senate and bicam columns show full appropriations."
    : component.note;
  const itemSource = get("item-source");
  itemSource.hidden = !component.floor_url;
  if (component.floor_url) {
    itemSource.href = component.floor_url;
    itemSource.textContent = "Floor video for this item · " + component.floor_time;
  }

  get("view-label").hidden = component.example_ids.length === 0;
  get("project-view").value = component.example_ids.length > 0 ? "example" : "all";
  get("project-search").value = "";
  currentPage = 0;
  renderProjects();
}

function resetPageAndRender() {
  currentPage = 0;
  renderProjects();
}

async function start() {
  try {
    const response = await fetch("senate-floor-proposals.json");
    if (!response.ok) throw new Error("Could not load proposal data");
    dataset = await response.json();
    const bicamSource = document.querySelector("main[data-bicam-source]").dataset.bicamSource;
    bicam = await fetch(bicamSource).then((result) => {
      if (!result.ok) throw new Error("Could not load bicam data");
      return result.json();
    }).catch(() => null);
    if (bicam) renderNamedTraces();
    for (const link of document.querySelectorAll(".trace-floor-link")) link.addEventListener("click", revealProposal);
    get("cohort").textContent = number.format(dataset.cohort_count) + " projects · " + pesos(dataset.cohort_php);
    get("register-count").textContent = dataset.register_count + " items · " + dataset.proposals.length + " senators";
    relatedItems = new Map();
    for (const entry of dataset.proposals) {
      for (const item of entry.components) {
        for (const id of item.candidate_ids) {
          if (!relatedItems.has(id)) relatedItems.set(id, []);
          relatedItems.get(id).push({entry, item});
        }
      }
    }
    const withoutLinks = Object.keys(dataset.projects).filter((id) => !relatedItems.has(id));
    unlinked = {
      id: "unlinked", name: "", title: "Flagged projects without a floor link",
      note: "The available floor record does not provide a usable project title, program or location link for these rows.",
      components: [{id: "projects", label: "Projects still to trace", note: "",
                    candidate_ids: withoutLinks, example_ids: []}],
    };
    get("unlinked-control").textContent = withoutLinks.length + " projects without a floor link";
    applySelection();
    showCohortSummary();
    renderAmountChart();
    get("amount-chart").hidden = false;
    get("load-status").hidden = true;
    get("explorer").hidden = false;
    if (location.hash === "#amount-chart") get("amount-chart").scrollIntoView();

    get("amount-scope").addEventListener("change", renderAmountChart);
    window.addEventListener("hashchange", applySelection);
    get("proposal-search").addEventListener("input", renderDirectory);
    get("components-filter").addEventListener("change", () => {
      if (get("components-filter").value === "matches" && !hasProjectLinks(component)) {
        const firstMatch = proposal.components.find(hasProjectLinks);
        if (firstMatch) location.hash = proposal.id + "/" + firstMatch.id;
      }
      renderComponents();
    });
    get("project-search").addEventListener("input", resetPageAndRender);
    get("project-view").addEventListener("change", resetPageAndRender);
    get("project-sort").addEventListener("change", resetPageAndRender);
    get("previous-page").addEventListener("click", () => { currentPage -= 1; renderProjects(); });
    get("next-page").addEventListener("click", () => { currentPage += 1; renderProjects(); });
  } catch (error) {
    get("load-status").textContent = "The proposal data could not be loaded. Reload to try again.";
    console.error(error);
  }
}

start();
