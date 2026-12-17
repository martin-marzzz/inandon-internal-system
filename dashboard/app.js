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
const signIn = document.querySelector("#sign-in");
const signInForm = document.querySelector("#sign-in-form");
const signInError = document.querySelector("#sign-in-error");
const signOutButton = document.querySelector("#sign-out");
const ordersPanel = document.querySelector("#orders-panel");

let current = "progress";
let loaded = [];
let loadError = "";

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

function formatDate(value) {
  if (!value) {
    return "";
  }
  const dateOnly = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(value));
  const date = dateOnly
    ? new Date(Number(dateOnly[1]), Number(dateOnly[2]) - 1, Number(dateOnly[3]))
    : new Date(value);
  if (Number.isNaN(date.getTime())) {
    return String(value);
  }
  return date.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function mapOrder(row) {
  const products = Array.isArray(row.order_items) ? row.order_items : [];
  return {
    order: row.order_id || "",
    date: formatDate(row.order_date),
    customer: [row.customer_first_name, row.customer_last_name].filter(Boolean).join(" "),
    shipFrom: row.ship_from || "",
    address: row.delivery_address || "",
    product: products.map((item) => item.product_name).filter(Boolean).join(", "),
    tracking: row.tracking_number || "",
    estimate: formatDate(row.est_delivery_date),
    comments: row.comments || "",
    done: Boolean(row.done),
  };
}

function visibleOrders() {
  const query = search.value.trim().toLowerCase();
  return loaded.filter((order) => {
    const inSection = current === "archive" ? order.done : !order.done;
    return inSection && (!query || order.order.toLowerCase().includes(query));
  });
}

function emptyMessage(section) {
  const query = search.value.trim();
  if (loadError) {
    return loadError;
  }
  return query ? section.empty + " Nothing matches " + query + "." : section.empty;
}

function renderProgress() {
  const matches = visibleOrders();
  cards.replaceChildren();
  if (!matches.length) {
    const note = document.createElement("p");
    note.className = "empty-note";
    note.textContent = emptyMessage(sections.progress);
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
  const matches = visibleOrders();
  rows.replaceChildren();
  if (!matches.length) {
    const row = document.createElement("tr");
    row.className = "empty";
    const cell = document.createElement("td");
    cell.colSpan = section.columns.length;
    cell.textContent = emptyMessage(section);
    row.appendChild(cell);
    rows.appendChild(row);
    return;
  }
  for (const order of matches) {
    const row = document.createElement("tr");
    for (const value of [
      order.order,
      order.date,
      order.customer,
      order.shipFrom,
      order.tracking,
      order.comments,
    ]) {
      const cell = document.createElement("td");
      cell.textContent = value || "None";
      row.appendChild(cell);
    }
    rows.appendChild(row);
  }
}

function renderCurrent() {
  if (current === "progress") {
    renderProgress();
  } else {
    renderArchive();
  }
}

function showSignInForm() {
  signIn.hidden = false;
  ordersPanel.hidden = true;
  signOutButton.hidden = true;
  loaded = [];
  loadError = "";
}

async function showOrders() {
  signIn.hidden = true;
  ordersPanel.hidden = false;
  signOutButton.hidden = false;
  loadError = "";
  loaded = [];
  renderCurrent();
  const loading = document.createElement("p");
  loading.className = "empty-note";
  loading.textContent = "Loading orders...";
  cards.replaceChildren(loading);

  let response;
  try {
    response = await fetch("/api/orders");
  } catch {
    loadError = "The order service is not reachable.";
    loaded = [];
    renderCurrent();
    return;
  }

  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (response.status === 401) {
    showSignInForm();
    return;
  }

  if (!response.ok || !Array.isArray(body)) {
    loadError = body && body.message
      ? body.message
      : "Orders could not be loaded.";
    loaded = [];
  } else {
    loaded = body.map(mapOrder);
  }
  renderCurrent();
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

signInForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  signInError.textContent = "";
  let response;
  try {
    response = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        password: document.querySelector("#password").value,
      }),
    });
  } catch {
    signInError.textContent = "Sign in could not be reached.";
    return;
  }
  if (!response.ok) {
    let message = "Wrong password.";
    try {
      const body = await response.json();
      if (body.message) {
        message = body.message;
      }
    } catch {
      message = "Wrong password.";
    }
    signInError.textContent = message;
    return;
  }
  document.querySelector("#password").value = "";
  await showOrders();
});

signOutButton.addEventListener("click", async () => {
  await fetch("/api/logout", { method: "POST" });
  showSignInForm();
});

showSection("progress");
setNavOpen(false);
showOrders();
