const sections = {
  progress: {
    title: "Orders in progress",
    search: "Search order number",
    columns: ["Order", "Date", "Customer", "Ship from", "Tracking", "Comments"],
    empty: "No orders in progress.",
  },
  archive: {
    title: "Archive",
    search: "Search order number",
    columns: ["Order", "Date", "Customer", "Ship from", "Tracking", "Comments"],
    empty: "No archived orders.",
  },
};

const toggle = document.querySelector("#nav-toggle");
const backdrop = document.querySelector("#nav-backdrop");
const nav = document.querySelector("#side-nav");
const heading = document.querySelector("#section-heading");
const search = document.querySelector("#order-search");
const progressView = document.querySelector("#progress-view");
const archiveView = document.querySelector("#archive-view");
const cards = document.querySelector("#order-cards");
const columnRow = document.querySelector("#section-columns");
const rows = document.querySelector("#order-rows");
const progressOrders = [
  {
    order: "90001",
    date: "Dec 16, 2026",
    customer: "Casey Sample",
    shipFrom: "CA",
    address: "100 Sample Street, Sample City",
    product: "Sample machine",
    tracking: "",
    estimate: "",
    comments: "",
  },
  {
    order: "90002",
    date: "Dec 15, 2026",
    customer: "Riley Sample",
    shipFrom: "GA",
    address: "200 Sample Avenue, Sample City",
    product: "Sample machine",
    tracking: "TRK-90002",
    estimate: "",
    comments: "Label created",
  },
  {
    order: "90003",
    date: "Dec 14, 2026",
    customer: "Avery Sample",
    shipFrom: "CN",
    address: "300 Sample Road, Sample City",
    product: "Sample subscription",
    tracking: "TRK-90003",
    estimate: "Dec 22, 2026",
    comments: "Waiting for delivery",
  },
];
let current = "progress";

function setNavOpen(open) {
  document.body.classList.toggle("nav-open", open);
  toggle.setAttribute("aria-expanded", String(open));
  backdrop.hidden = !open;
  nav.inert = !open;
  if (open) {
    nav.querySelector("[aria-current='page']").focus();
  }
}

function showSection(id) {
  const section = sections[id];
  current = id;
  heading.textContent = section.title;
  search.placeholder = section.search;
  search.setAttribute("aria-label", section.search);
  search.value = "";
  progressView.hidden = id !== "progress";
  archiveView.hidden = id !== "archive";
  if (id === "archive") {
    columnRow.replaceChildren();
    for (const name of section.columns) {
      const cell = document.createElement("th");
      cell.textContent = name;
      columnRow.appendChild(cell);
    }
  }
  for (const button of nav.querySelectorAll("button")) {
    if (button.dataset.section === id) {
      button.setAttribute("aria-current", "page");
    } else {
      button.removeAttribute("aria-current");
    }
  }
  renderCurrent();
}

function orderTone(order) {
  if (!order.tracking) {
    return "red";
  }
  if (!order.estimate) {
    return "yellow";
  }
  return "green";
}

function detailLine(list, label, value) {
  const term = document.createElement("dt");
  term.textContent = label;
  const data = document.createElement("dd");
  data.textContent = value || "None";
  list.appendChild(term);
  list.appendChild(data);
}

function renderProgress() {
  const query = search.value.trim().toLowerCase();
  const matches = progressOrders.filter((order) => order.order.toLowerCase().includes(query));
  cards.replaceChildren();
  if (!matches.length) {
    const note = document.createElement("p");
    note.className = "empty-note";
    note.textContent = query
      ? "No orders in progress match " + search.value.trim() + "."
      : "No orders in progress.";
    cards.appendChild(note);
    return;
  }
  for (const order of matches) {
    const card = document.createElement("article");
    card.className = "order-card " + orderTone(order);
    const title = document.createElement("h3");
    title.textContent = order.order;
    const list = document.createElement("dl");
    detailLine(list, "Date", order.date);
    detailLine(list, "Customer", order.customer);
    detailLine(list, "Product", order.product);
    detailLine(list, "Ship from", order.shipFrom);
    detailLine(list, "Address", order.address);
    detailLine(list, "Tracking", order.tracking);
    detailLine(list, "Est. delivery", order.estimate);
    detailLine(list, "Comments", order.comments);
    card.append(title, list);
    cards.appendChild(card);
  }
}

function renderArchive() {
  const section = sections.archive;
  const query = search.value.trim();
  rows.replaceChildren();
  const row = document.createElement("tr");
  row.className = "empty";
  const cell = document.createElement("td");
  cell.colSpan = section.columns.length;
  cell.textContent = query
    ? section.empty + " Nothing matches " + query + "."
    : section.empty;
  row.appendChild(cell);
  rows.appendChild(row);
}

function renderCurrent() {
  if (current === "progress") {
    renderProgress();
  } else {
    renderArchive();
  }
}

toggle.addEventListener("click", () => {
  setNavOpen(!document.body.classList.contains("nav-open"));
});

backdrop.addEventListener("click", () => setNavOpen(false));

nav.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) {
    return;
  }
  showSection(button.dataset.section);
  setNavOpen(false);
  toggle.focus();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && document.body.classList.contains("nav-open")) {
    setNavOpen(false);
    toggle.focus();
  }
});

search.addEventListener("input", renderCurrent);
showSection("progress");
setNavOpen(false);
