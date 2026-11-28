const form = document.querySelector("#search-form");
const input = document.querySelector("#search-input");

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("./sw.js"));
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const value = input.value.trim();
  if (!value) return;

  let destination;
  if (/^https?:\/\//i.test(value)) {
    destination = value;
  } else if (/^[a-z0-9.-]+\.[a-z]{2,}(\/.*)?$/i.test(value)) {
    destination = `https://${value}`;
  } else {
    destination = `https://www.google.com/search?q=${encodeURIComponent(value)}`;
  }
  window.location.assign(destination);
});
