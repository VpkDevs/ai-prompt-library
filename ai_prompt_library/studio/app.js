"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const catalog = JSON.parse(byId("catalog-json").textContent);
  const categories = [...new Set(catalog.map(item => item.category))].sort();
  const secondPass = "\n\n## Quality pass before delivery\nDraft a complete answer first. Then challenge its assumptions, remove generic filler, check every stated constraint and success criterion, and substantially improve the strongest parts. Return only the improved deliverable. Label any claim you could not verify.";
  const search = byId("search");
  const category = byId("category");
  let current = null;
  let fields = new Map();
  const drafts = new Map();
  for (const item of categories) category.add(new Option(item, item));

  function renderCatalog() {
    const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const matches = catalog.filter(item => {
      const haystack = [item.title, item.id.replaceAll("_", " "), item.description, item.category, ...item.tags].join(" ").toLowerCase();
      return (!category.value || item.category === category.value) && terms.every(term => haystack.includes(term));
    });
    byId("count").textContent = `${matches.length} FOUND`;
    byId("empty").hidden = matches.length !== 0;
    byId("cards").replaceChildren(...matches.map(item => {
      const li = document.createElement("li");
      const button = document.createElement("button");
      const group = document.createElement("small");
      button.type = "button";
      button.className = "card";
      button.textContent = item.title;
      button.setAttribute("aria-pressed", String(current === item));
      group.textContent = item.category;
      button.append(group);
      button.addEventListener("click", () => {
        // Do not recreate the focused card when choosing a prompt.
        for (const card of byId("cards").querySelectorAll("button")) card.setAttribute("aria-pressed", String(card === button));
        if (current !== item) pick(item);
        if (matchMedia("(max-width: 720px)").matches) byId("prompt-title").focus();
      });
      li.append(button);
      return li;
    }));
  }

  function pick(item) {
    if (current) drafts.set(current.id, new Map([...fields].map(([key, input]) => [key, input.value])));
    current = item;
    fields = new Map();
    byId("editor").hidden = false;
    byId("prompt-title").textContent = item.title;
    byId("prompt-title").tabIndex = -1;
    byId("prompt-category").textContent = item.category.toUpperCase();
    byId("description").textContent = item.description;
    byId("inputs").replaceChildren(...item.variables.map((variable, index) => {
      const node = document.createElement("div");
      const label = document.createElement("label");
      const help = document.createElement("p");
      const field = document.createElement("textarea");
      const detail = document.createElement("small");
      node.className = "field";
      field.id = "variable-" + index;
      field.value = drafts.get(item.id)?.get(variable.name) || "";
      field.rows = /(context|notes|transcript|diff|brief|evidence|constraints)/.test(variable.name) ? 3 : 1;
      field.setAttribute("aria-describedby", "help-" + index);
      if (variable.required) field.setAttribute("aria-required", "true");
      label.htmlFor = field.id;
      label.textContent = variable.name.replaceAll("_", " ") + " ";
      detail.textContent = variable.required ? "(required)" : "(optional)";
      label.append(detail);
      help.id = "help-" + index;
      help.textContent = variable.description;
      if (variable.example) field.placeholder = variable.example;
      field.addEventListener("input", preview);
      fields.set(variable.name, field);
      node.append(label, help, field);
      return node;
    }));
    byId("tips").replaceChildren(...item.best_practices.map(tip => {
      const li = document.createElement("li");
      li.textContent = tip;
      return li;
    }));
    preview();
  }

  function preview() {
    if (!current) return;
    const required = current.variables.filter(variable => variable.required);
    const waiting = required.filter(variable => !fields.get(variable.name).value.trim());
    const missing = new Set(waiting.map(variable => variable.name));
    const filled = required.length - waiting.length;
    byId("preview").value = current.parts.map(([literal, field]) => literal + (field ? (
      missing.has(field) ? "[add " + field.replaceAll("_", " ") + "]" : fields.get(field).value
    ) : "")).join("") + (byId("refine").checked ? secondPass : "");
    byId("progress").textContent = `${filled}/${required.length} REQUIRED`;
    byId("missing").textContent = waiting.length ? "Fill the required inputs to copy or download." : "Ready to copy or download.";
    for (const id of ["copy", "download"]) byId(id).disabled = waiting.length > 0;
    byId("feedback").textContent = "";
  }

  search.addEventListener("input", renderCatalog);
  category.addEventListener("change", renderCatalog);
  byId("refine").addEventListener("change", preview);
  byId("examples").addEventListener("click", () => {
    for (const variable of current.variables) {
      const field = fields.get(variable.name);
      if (!field.value.trim()) field.value = variable.example;
    }
    preview();
    byId("feedback").textContent = "Sample inputs filled the blank fields.";
  });
  byId("clear").addEventListener("click", () => {
    for (const field of fields.values()) field.value = "";
    preview();
    fields.values().next().value?.focus();
  });
  byId("copy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(byId("preview").value);
      byId("feedback").textContent = "Prompt copied.";
    } catch {
      byId("preview").focus();
      byId("preview").select();
      byId("feedback").textContent = "Prompt selected. Use your browser’s Copy command.";
    }
  });
  byId("download").addEventListener("click", () => {
    const url = URL.createObjectURL(new Blob([byId("preview").value], { type: "text/plain;charset=utf-8" }));
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = current.id + ".txt";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    byId("feedback").textContent = "Prompt download started.";
  });
  if (catalog.length) pick(catalog[0]);
  renderCatalog();
})();
