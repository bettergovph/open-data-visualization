"use strict";

const get = (id) => document.getElementById(id);
const integer = new Intl.NumberFormat("en-PH");
const decimal = new Intl.NumberFormat("en-PH", { maximumFractionDigits: 2 });
const pesos = (value) => "₱" + integer.format(value);
const short = (value) => value >= 1e9
  ? "₱" + decimal.format(value / 1e9) + "B"
  : "₱" + decimal.format(value / 1e6) + "M";
const normalize = (value) => value.normalize("NFKC").toLowerCase();
const countLabel = (count) => integer.format(count) + (count === 1 ? " line" : " lines");
const pageSize = 25;
const sorts = {
  retained: (a, b) => b.retained_php - a.retained_php,
  bicam: (a, b) => b.bicam_php - a.bicam_php,
  increase: (a, b) => b.bicam_increase_php - a.bicam_increase_php,
  title: (a, b) => a.title.localeCompare(b.title, "en-PH"),
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function source(label, url) {
  const link = element("a", label);
  link.href = url;
  return link;
}

function projectRow(project, isHouse) {
  const row = element("tr");
  const title = element("th", project.title, "project-title");
  title.scope = "row";
  title.append(element("small", [project.region, project.office, project.program].join(" · ")), element("small", project.id));
  const links = element("td", undefined, "report-sources");
  if (project.house_pdf) links.append(source("House PDF", project.house_pdf));
  links.append(source("Senate PDF", project.senate_pdf));
  if (project.bicam_pdf) links.append(source("Bicam PDF", project.bicam_pdf));
  row.append(title);
  if (isHouse) row.append(element("td", pesos(project.house_php), "amount"));
  row.append(element("td", pesos(project.senate_php), "amount"), element("td", pesos(project.bicam_php), "amount"));
  if (isHouse) {
    row.append(element("td", "+" + pesos(project.bicam_increase_php), "amount"), element("td", project.outcome));
  } else {
    row.append(element("td", pesos(project.retained_php), "amount"));
  }
  row.append(links);
  return row;
}

function start(rows, isHouse) {
  const query = get("query");
  const groupBy = get("group-by");
  const filters = { region: get("region"), program: get("program") };
  const amountKey = isHouse ? "bicam_php" : "retained_php";
  const amountLabel = isHouse ? " in bicam" : " retained";
  let page = 0;

  for (const [field, select] of Object.entries(filters)) {
    const values = [...new Set(rows.map((project) => project[field]))].sort((a, b) => a.localeCompare(b, "en-PH", { numeric: true }));
    select.append(...values.map((value) => new Option(value, value)));
  }

  function renderTable() {
    const search = normalize(query.value.trim());
    const filtered = rows.filter((project) => (
      (!filters.region.value || project.region === filters.region.value) &&
      (!filters.program.value || project.program === filters.program.value) &&
      (!search || normalize([project.title, project.office, project.id].join(" ")).includes(search))
    )).sort(sorts[get("sort").value]);
    const pages = Math.ceil(filtered.length / pageSize);
    const shown = filtered.slice(page * pageSize, (page + 1) * pageSize);
    get("results").textContent = filtered.length
      ? countLabel(filtered.length) + " · " + pesos(filtered.reduce((total, row) => total + row[amountKey], 0)) + amountLabel
      : "No project lines match the search and filters.";
    get("project-rows").replaceChildren(...shown.map((project) => projectRow(project, isHouse)));
    get("project-table").hidden = !shown.length;
    get("pagination").hidden = pages <= 1;
    get("page-number").textContent = "Page " + (page + 1) + " of " + pages;
    get("previous").disabled = page === 0;
    get("next").disabled = page + 1 >= pages;
  }

  function resetTable() {
    page = 0;
    renderTable();
  }

  function renderChart() {
    const field = groupBy.value;
    const groups = new Map();
    for (const row of rows) {
      const label = row[field];
      if (!groups.has(label)) groups.set(label, { label, count: 0, amount: 0 });
      const group = groups.get(label);
      group.amount += row[amountKey];
      group.count += 1;
    }
    const ordered = [...groups.values()].sort((a, b) => b.amount - a.amount);
    const largest = ordered[0].amount;
    get("chart-rows").replaceChildren(...ordered.map(({ label, count, amount }) => {
      const item = element("li");
      const button = element("button", undefined, "report-bar");
      button.type = "button";
      button.title = countLabel(count) + " · " + pesos(amount);
      const name = element("span", label);
      name.append(element("small", countLabel(count)));
      const track = element("span", undefined, "report-track");
      track.setAttribute("aria-hidden", "true");
      const fill = element("i");
      fill.style.width = 100 * amount / largest + "%";
      track.append(fill);
      button.append(name, track, element("strong", short(amount)));
      button.addEventListener("click", () => {
        query.value = "";
        filters.region.value = "";
        filters.program.value = "";
        filters[field].value = label;
        resetTable();
        filters[field].focus();
      });
      item.append(button);
      return item;
    }));
  }

  groupBy.addEventListener("change", renderChart);
  query.addEventListener("input", resetTable);
  for (const field of ["region", "program", "sort"]) get(field).addEventListener("change", resetTable);
  get("previous").addEventListener("click", () => { page -= 1; renderTable(); });
  get("next").addEventListener("click", () => { page += 1; renderTable(); });
  renderChart();
  renderTable();
}

async function load() {
  try {
    const config = document.querySelector("main[data-source]").dataset;
    const response = await fetch(config.source);
    if (!response.ok) throw new Error("Could not load the project data");
    const { rows } = await response.json();
    start(rows, config.cohort === "house");
    get("load-status").hidden = true;
    get("report").hidden = false;
    if (location.hash === "#line-items") get("line-items").scrollIntoView();
  } catch {
    get("load-status").textContent = "The chart and table could not be loaded. The full CSV is available above.";
  }
}

load();
