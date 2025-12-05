document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("resumeForm");
  const loading = document.getElementById("loadingIndicator");

  if (!form || !loading) return;

  form.addEventListener("submit", () => {
    loading.classList.remove("d-none");
  });
});
