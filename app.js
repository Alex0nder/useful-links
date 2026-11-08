(function () {
  const GROUPS = [
    ["all", "All"],
    ["favorites", "Favorites"],
    ["design", "Design"],
    ["ui-code", "UI Code"],
    ["figma", "Figma"],
    ["ai", "AI & work"],
    ["tools", "Tools"],
    ["essays", "Essays"],
    ["metrics", "Metrics"],
    ["fintech", "Fintech"],
  ];
  const BATCH = 24;

  const links = (window.LINKS || []).map((link) => ({
    ...link,
    favorite: (link.types || []).includes("favorite"),
    domain: domainOf(link.url),
    haystack: [
      link.title,
      link.url,
      link.section,
      link.about,
      link.why,
      (link.types || []).join(" "),
      (link.related || []).map((r) => r.title).join(" "),
    ]
      .join(" ")
      .toLowerCase(),
  }));

  const nav = document.getElementById("nav");
  const search = document.getElementById("search");
  const grid = document.getElementById("grid");
  const empty = document.getElementById("empty");
  const sentinel = document.getElementById("sentinel");

  const params = new URLSearchParams(location.search);
  const state = {
    group: GROUPS.some(([id]) => id === params.get("s")) ? params.get("s") : "all",
    query: params.get("q") || "",
  };
  let filtered = [];
  let rendered = 0;

  function domainOf(url) {
    try {
      const u = new URL(url);
      const host = u.hostname.replace(/^www\./, "");
      if (host === "github.com") {
        return "github.com" + u.pathname.split("/").slice(0, 3).join("/");
      }
      return host;
    } catch {
      return url;
    }
  }

  function matches(link, group, terms) {
    if (group === "favorites") {
      if (!link.favorite) return false;
    } else if (group !== "all" && link.group !== group) {
      return false;
    }
    return terms.every((term) => link.haystack.includes(term));
  }

  function renderNav() {
    const terms = queryTerms();
    const counts = Object.fromEntries(GROUPS.map(([id]) => [id, 0]));
    for (const link of links) {
      if (!matches(link, "all", terms)) continue;
      counts.all += 1;
      if (link.favorite) counts.favorites += 1;
      counts[link.group] = (counts[link.group] || 0) + 1;
    }
    nav.replaceChildren(
      ...GROUPS.map(([id, label]) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "nav__item";
        button.setAttribute("aria-pressed", String(id === state.group));
        button.dataset.group = id;
        button.innerHTML = `<span></span><span class="nav__count">${counts[id] || 0}</span>`;
        button.firstChild.textContent = label;
        return button;
      })
    );
  }

  function queryTerms() {
    return state.query.toLowerCase().split(/\s+/).filter(Boolean);
  }

  function card(link) {
    const a = document.createElement("a");
    a.className = link.favorite ? "card card--favorite" : "card";
    a.href = link.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.title = [link.about, link.why].filter(Boolean).join(" ");

    const media = document.createElement("div");
    media.className = "card__media";
    if (link.image) {
      const img = document.createElement("img");
      img.src = link.image;
      img.alt = "";
      img.loading = "lazy";
      img.decoding = "async";
      img.onerror = () => img.replaceWith(placeholder(link));
      media.append(img);
    } else {
      media.append(placeholder(link));
    }
    if (link.favorite) {
      const mark = document.createElement("span");
      mark.className = "card__fav";
      mark.textContent = "Favorite";
      mark.setAttribute("aria-hidden", "true");
      media.append(mark);
    }

    const text = document.createElement("div");
    text.className = "card__text";
    const title = document.createElement("span");
    title.className = "card__title";
    title.textContent = link.title;
    const domain = document.createElement("span");
    domain.className = "card__domain";
    domain.textContent = link.domain;
    text.append(title, domain);

    a.append(media, text);
    return a;
  }

  function placeholder(link) {
    const el = document.createElement("span");
    el.className = "card__placeholder";
    el.textContent = link.domain.startsWith("github.com/") ? link.domain.slice(11) : link.domain;
    return el;
  }

  function renderMore() {
    const next = filtered.slice(rendered, rendered + BATCH);
    grid.append(...next.map(card));
    rendered += next.length;
  }

  function fill() {
    while (rendered < filtered.length && sentinel.getBoundingClientRect().top < innerHeight + 1200) {
      renderMore();
    }
  }

  function apply() {
    const terms = queryTerms();
    filtered = links.filter((link) => matches(link, state.group, terms));
    rendered = 0;
    grid.replaceChildren();
    renderMore();
    fill();
    empty.hidden = filtered.length > 0;
    renderNav();
    syncUrl();
  }

  function syncUrl() {
    const next = new URLSearchParams();
    if (state.query) next.set("q", state.query);
    if (state.group !== "all") next.set("s", state.group);
    const qs = next.toString();
    history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
  }

  nav.addEventListener("click", (event) => {
    const button = event.target.closest(".nav__item");
    if (!button) return;
    state.group = button.dataset.group;
    apply();
    window.scrollTo({ top: 0 });
  });

  let timer;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      state.query = search.value.trim();
      apply();
    }, 120);
  });

  search.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && search.value) {
      search.value = "";
      state.query = "";
      apply();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "/" && document.activeElement !== search) {
      event.preventDefault();
      search.focus();
    }
  });

  new IntersectionObserver(
    (entries) => {
      if (entries[0].isIntersecting) fill();
    },
    { rootMargin: "1200px 0px" }
  ).observe(sentinel);

  search.value = state.query;
  apply();
})();
