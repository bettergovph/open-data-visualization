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

function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

function readSelection() {
  const [proposalId, componentId] = location.hash.slice(1).split("/");
  const nextProposal = dataset.proposals.find((entry) => entry.id === proposalId) ?? dataset.proposals[0];
  const nextComponent = nextProposal.components.find((entry) => entry.id === componentId)
    ?? nextProposal.components[0];
  return { nextProposal, nextComponent };
}

function renderDirectory() {
  const query = normalized(get("proposal-search").value.trim());
  const links = dataset.proposals
    .filter((entry) => normalized(entry.name + " " + entry.title).includes(query))
    .map((entry) => {
      const link = element("a");
      link.href = "#" + entry.id;
      if (entry.id === proposal.id) link.setAttribute("aria-current", "true");
      link.append(element("strong", entry.name), element("small", entry.title));
      return link;
    });
  get("proposal-list").replaceChildren(...links);
  get("directory-empty").hidden = links.length > 0;
}

function renderProposal() {
  get("speaker").textContent = proposal.name;
  get("proposal-title").textContent = proposal.title;
  get("proposal-note").textContent = proposal.note;
  const source = get("floor-source");
  source.href = proposal.floor_url;
  source.textContent = "Floor video · " + proposal.floor_time;
  const rows = proposal.components.map((entry) => {
    const row = element("tr");
    const title = element("td");
    const link = element("a", entry.label);
    link.className = "component-button";
    link.href = "#" + proposal.id + "/" + entry.id;
    if (entry.id === component.id) {
      row.classList.add("active");
      link.setAttribute("aria-current", "true");
    }
    title.append(link);
    const amount = element("td", entry.floor_php == null ? "Unstated" : pesos(entry.floor_php));
    const count = element("td", number.format(entry.candidate_ids.length));
    amount.className = count.className = "amount";
    row.append(title, amount, count);
    return row;
  });
  get("components").replaceChildren(...rows);
}

function projectRow(project) {
  const row = element("tr");
  const title = element("td", project.title);
  title.className = "project-title";
  const code = element("span", project.senate_id);
  code.className = "project-meta";
  title.append(code);
  const geography = element("td", project.region);
  geography.className = "project-location";
  const office = element("span", project.office);
  office.className = "project-meta";
  geography.append(office);
  const amount = element("td", pesos(project.senate_php));
  amount.className = "amount";
  const source = element("td");
  const link = element("a", "PDF p. " + project.senate_pdf_page);
  link.href = project.senate_pdf_url;
  link.target = "_blank";
  link.rel = "noopener";
  link.setAttribute("aria-label", "Senate annex PDF page " + project.senate_pdf_page + " for " + project.senate_id);
  source.append(link);
  row.append(title, geography, amount, source);
  return row;
}

const comparators = {
  amount: (a, b) => b.senate_php - a.senate_php || annexIndex(a) - annexIndex(b),
  annex: (a, b) => annexIndex(a) - annexIndex(b),
  title: (a, b) => a.title.localeCompare(b.title, "en-PH"),
};

function renderProjects() {
  const example = component.example_ids.length > 0 && get("project-view").value === "example";
  const ids = example ? component.example_ids : component.candidate_ids;
  const query = normalized(get("project-search").value.trim());
  const projects = ids.map((id) => dataset.projects[id])
    .filter((row) => normalized(
      [row.title, row.office, row.region, row.senate_id, row.program, row.subprogram].join(" ")
    ).includes(query))
    .sort(comparators[get("project-sort").value]);
  const pages = Math.ceil(projects.length / pageSize);
  currentPage = Math.min(currentPage, Math.max(0, pages - 1));
  const shown = projects.slice(currentPage * pageSize, (currentPage + 1) * pageSize);
  const total = projects.reduce((sum, row) => sum + row.senate_php, 0);

  get("project-controls").hidden = ids.length === 0;
  get("project-table").hidden = shown.length === 0;
  get("project-rows").replaceChildren(...shown.map(projectRow));
  get("pagination").hidden = pages <= 1;
  get("previous-page").disabled = currentPage === 0;
  get("next-page").disabled = currentPage + 1 >= pages;
  get("page-number").textContent = "Page " + (currentPage + 1) + " of " + pages;
  const label = example ? "in the exact-fit example" : "in the candidate list";
  if (ids.length === 0) {
    get("project-status").textContent = "No project-level candidates available for this component.";
  } else if (shown.length === 0) {
    get("project-status").textContent = "No projects match your search.";
  } else {
    const count = number.format(projects.length) + (projects.length === 1 ? " project" : " projects");
    get("project-status").textContent = count + " " + label + " · " + pesos(total)
      + (query ? " across filtered results" : "");
  }
}

function applySelection() {
  const { nextProposal, nextComponent } = readSelection();
  if (nextProposal === proposal && nextComponent === component) return;
  proposal = nextProposal;
  component = nextComponent;
  renderDirectory();
  renderProposal();
  get("projects-title").textContent = "Potential project matches · " + component.label;
  get("component-note").textContent = component.note;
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
    get("cohort").textContent = number.format(dataset.cohort_count) + " projects · " + pesos(dataset.cohort_php);
    applySelection();
    get("load-status").hidden = true;
    get("explorer").hidden = false;

    window.addEventListener("hashchange", applySelection);
    get("proposal-search").addEventListener("input", renderDirectory);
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
