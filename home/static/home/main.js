document.addEventListener("DOMContentLoaded", function () {

    // 1. Shadow on the header when scrolling
    const header = document.getElementById("siteHeader");
    window.addEventListener("scroll", function () {
        if (header) header.classList.toggle("scrolled", window.scrollY > 20);
    });

    // 2. Mobile menu
    const toggle = document.getElementById("menuToggle");
    const collapse = document.getElementById("navCollapse");
    if (toggle && collapse) {
        toggle.addEventListener("click", function () {
            collapse.classList.toggle("open");
        });
    }

    // 3. "Hi, name" dropdown (desktop)
    const userMenu = document.getElementById("userMenu");
    const userBtn = document.getElementById("userBtn");
    if (userMenu && userBtn) {
        userBtn.addEventListener("click", function (event) {
            event.stopPropagation();
            userMenu.classList.toggle("open");
        });
        document.addEventListener("click", function () {
            userMenu.classList.remove("open");
        });
    }

    // 4. Back-to-top button
    const backToTop = document.getElementById("backToTop");
    if (backToTop) {
        window.addEventListener("scroll", function () {
            backToTop.classList.toggle("show", window.scrollY > 300);
        });
        backToTop.addEventListener("click", function (event) {
            event.preventDefault();
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    // 5. Filter buttons on the Opportunities page
    const filterButtons = document.querySelectorAll(".filter-btn");
    const items = document.querySelectorAll(".opp-item");

    function applyFilter(filter) {
        filterButtons.forEach(function (b) {
            b.classList.toggle("active", b.dataset.filter === filter);
        });
        items.forEach(function (item) {
            const show = filter === "all" || item.dataset.category === filter;
            item.style.display = show ? "block" : "none";
        });
    }

    filterButtons.forEach(function (btn) {
        btn.addEventListener("click", function () {
            applyFilter(btn.dataset.filter);
        });
    });

    if (filterButtons.length) {
        const wanted = new URLSearchParams(window.location.search).get("filter");
        if (wanted) applyFilter(wanted);
    }

    // 6. Count-up numbers and fade-in on scroll
    function runCounter(el) {
        const target = parseInt(el.dataset.target, 10) || 0;
        let current = 0;
        const step = Math.max(1, Math.ceil(target / 50));
        el.textContent = "0";
        const timer = setInterval(function () {
            current += step;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            el.textContent = current.toLocaleString();
        }, 30);
    }

    const animated = document.querySelectorAll(".reveal, .counter");
    if (!("IntersectionObserver" in window)) {
        animated.forEach(function (el) { el.classList.add("show"); });
        return;
    }

    const observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            if (entry.target.classList.contains("counter")) {
                runCounter(entry.target);
            } else {
                entry.target.classList.add("show");
            }
            observer.unobserve(entry.target);
        });
    }, { threshold: 0.15 });

    animated.forEach(function (el) { observer.observe(el); });
});