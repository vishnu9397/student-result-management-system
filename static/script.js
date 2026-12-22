// Student Result Management System — client-side validation & helpers
document.addEventListener("DOMContentLoaded", () => {
  // Highlight marks below the pass mark (40) as the admin types.
  document.querySelectorAll('input[name^="marks_"]').forEach((input) => {
    const check = () => {
      const v = parseFloat(input.value);
      input.style.borderColor = !isNaN(v) && v < 40 ? "#dc2626" : "";
      input.style.background = !isNaN(v) && v < 40 ? "#fef2f2" : "";
    };
    input.addEventListener("input", check);
    check();
  });

  // Uppercase register numbers automatically.
  document.querySelectorAll('input[name="register_no"]').forEach((input) => {
    input.addEventListener("input", () => { input.value = input.value.toUpperCase(); });
  });
});
