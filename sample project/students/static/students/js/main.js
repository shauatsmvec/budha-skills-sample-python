document.addEventListener("DOMContentLoaded", function () {
    const menuToggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("sidebar");
    const backdrop = document.getElementById("sidebarBackdrop");

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove("open");
        if (backdrop) backdrop.classList.remove("open");
    }

    if (menuToggle && sidebar && backdrop) {
        menuToggle.addEventListener("click", function () {
            sidebar.classList.toggle("open");
            backdrop.classList.toggle("open");
        });
        backdrop.addEventListener("click", closeSidebar);
    }

    // Dismissible notification alerts
    document.querySelectorAll(".alert-close").forEach(function (button) {
        button.addEventListener("click", function () {
            const alertBox = button.closest(".alert");
            if (alertBox) {
                alertBox.remove();
            }
        });
    });

    // Extra confirmation prompt when submitting delete form
    document.querySelectorAll("form[data-confirm-delete]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const studentName = form.getAttribute("data-confirm-delete");
            if (!window.confirm("Confirm deletion of student: " + studentName + "?")) {
                event.preventDefault();
            }
        });
    });
});
