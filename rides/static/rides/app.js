const $$ = (selector) => document.querySelectorAll(selector);

// Phone menu
$$("[data-menu]").forEach((el) => el.addEventListener("click", () => document.body.classList.toggle("menu-open")));

// Dismiss messages
$$(".note button").forEach((b) => b.addEventListener("click", () => b.parentElement.remove()));

// Live search: hides items whose text does not match
$$("[data-filter]").forEach((input) => input.addEventListener("input", () => {
  const word = input.value.trim().toLowerCase();
  $$("[data-item]").forEach((item) => { item.hidden = !item.textContent.toLowerCase().includes(word); });
}));

// Confirm risky actions and stop double submits
$$("form").forEach((form) => form.addEventListener("submit", (event) => {
  if (form.dataset.confirm && !confirm(form.dataset.confirm)) return event.preventDefault();
  setTimeout(() => form.querySelectorAll("button").forEach((b) => { b.disabled = true; }));
}));
// Re-enable buttons when the user comes back with the Back button
addEventListener("pageshow", () => $$("button").forEach((b) => { b.disabled = false; }));
