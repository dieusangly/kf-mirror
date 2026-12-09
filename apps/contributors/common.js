"use strict";

const feedback = document.querySelector("#feedback");
const loginForm = document.querySelector("#login-form");
const dateFormat = new Intl.DateTimeFormat("fr-FR", {dateStyle: "medium", timeStyle: "short"});
let user;
let renderSequence = 0;
let sessionSequence = 0;

const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[character]);
const normalize = (value) => value.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
const formattedDate = (date) => dateFormat.format(new Date(date));
function route(params = {}) {
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => value)).toString();
  return query ? "/?" + query : "/";
}

function externalLink(url, label) {
  try {
    if (!["http:", "https:"].includes(new URL(url).protocol)) return "";
  } catch {
    return "";
  }
  return `<a href="${escape(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
}

async function jsonRequest(url, data) {
  const session = sessionSequence;
  const response = await fetch(url, data === undefined ? {} : {
    method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data),
  });
  const result = await response.json();
  if (response.status === 401 && url !== "/api/login" && user && session === sessionSequence) {
    showSignedOut("Votre session a expiré. Connectez-vous à nouveau.");
  }
  if (!response.ok) throw new Error(result.error || "Une erreur est survenue.");
  return result;
}

function announce(message) {
  feedback.hidden = !message;
  feedback.textContent = message || "";
  if (message) feedback.focus();
}

function openForm(form, prepare) {
  form.reset();
  form.querySelector(".form-error").hidden = true;
  prepare?.();
  form.closest("dialog").showModal();
}

function showSignedOut(message) {
  sessionSequence++;
  renderSequence++;
  user = undefined;
  resetWorkspace();
  for (const dialog of document.querySelectorAll("dialog")) {
    dialog.close();
    dialog.querySelector("form").reset();
  }
  document.querySelector("#account-name").replaceChildren();
  for (const id of ["app-nav", "sign-out", "account-name", "load-status"]) {
    document.getElementById(id).hidden = true;
  }
  document.querySelector("#sign-in").hidden = false;
  document.querySelector("#signed-out").hidden = false;
  announce(message);
}

async function showSignedIn(profile) {
  const session = ++sessionSequence;
  user = profile;
  const status = document.querySelector("#load-status");
  status.textContent = "Chargement…";
  status.hidden = false;
  document.querySelector("#signed-out").hidden = true;
  document.querySelector("#sign-in").hidden = true;
  document.querySelector("#sign-out").hidden = false;
  const name = document.querySelector("#account-name");
  name.textContent = profile.name;
  name.hidden = false;
  announce();
  try {
    await loadWorkspace(session);
    if (session !== sessionSequence) return;
    document.querySelector("#app-nav").hidden = false;
    status.hidden = true;
    render();
  } catch {
    if (session === sessionSequence) status.textContent = "L’espace est indisponible. Rechargez la page.";
  }
}

document.querySelector("#sign-in").addEventListener("click", () => {
  openForm(loginForm);
  loginForm.elements.email.focus();
});
loginForm.closest("dialog").addEventListener("close", () => loginForm.reset());
document.querySelector("#sign-out").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  try {
    await jsonRequest("/api/logout", {});
    showSignedOut("Vous êtes déconnecté.");
  } catch {
    announce("La déconnexion est indisponible. Réessayez.");
  } finally {
    button.disabled = false;
  }
});
for (const dialog of document.querySelectorAll("dialog")) {
  dialog.querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click", () => {
    if (dialog.querySelector("form").getAttribute("aria-busy") !== "true") dialog.close();
  }));
  dialog.addEventListener("cancel", (event) => {
    if (dialog.querySelector("form").getAttribute("aria-busy") === "true") event.preventDefault();
  });
}
loginForm.addEventListener("submit", async event => {
  event.preventDefault();
  const button = event.submitter || loginForm.querySelector('[type="submit"]');
  const errorBox = loginForm.querySelector(".form-error");
  if (button.disabled) return;
  button.disabled = true;
  errorBox.hidden = true;
  loginForm.setAttribute("aria-busy", "true");
  try {
    const {user: profile} = await jsonRequest("/api/login", Object.fromEntries(new FormData(loginForm)));
    loginForm.closest("dialog").close();
    await showSignedIn(profile);
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.hidden = false;
  } finally {
    button.disabled = false;
    loginForm.removeAttribute("aria-busy");
  }
});

async function start() {
  const status = document.querySelector("#load-status");
  try {
    const {user: profile} = await jsonRequest("/api/session");
    if (profile) await showSignedIn(profile);
    else showSignedOut();
  } catch {
    status.textContent = "La connexion est indisponible. Rechargez la page.";
  }
}

