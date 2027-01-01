// The site works without JavaScript. This adds the phone menu, the Copy buttons and friendlier form messages.
{
  const menu = document.querySelector(".menu");
  const nav = document.getElementById("nav");
  const open = (yes) => {
    menu.setAttribute("aria-expanded", yes);
    menu.textContent = yes ? "Close" : "Menu";
    nav.classList.toggle("open", yes);
  };
  menu.addEventListener("click", () => open(menu.getAttribute("aria-expanded") !== "true"));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
      open(false);
      menu.focus();
    }
  });

  const year = document.getElementById("year");
  year.textContent = Math.max(Number(year.textContent), new Date().getFullYear());

  for (const box of document.querySelectorAll(".code:not(.plain)")) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Copy";
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(box.querySelector("code").textContent);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select the text to copy it";
      }
      setTimeout(() => (button.textContent = "Copy"), 2000);
    });
    box.append(button);
  }

  const form = document.getElementById("contact-form");
  if (form) {
    const status = document.getElementById("form-status");
    const button = form.querySelector("button");
    const problems = {
      name: () => "Please enter your name.",
      email: (f) => (f.value.trim() ? "This does not look like an email address. Example: name@example.com" : "Please enter your email, so I can answer."),
      message: () => "Please write a message.",
    };
    const check = (field) => {
      const bad = !field.value.trim() || !field.checkValidity();
      document.getElementById(`${field.id}-error`).textContent = bad ? problems[field.id](field) : "";
      field.setAttribute("aria-invalid", bad);
      return !bad;
    };
    const fields = Object.keys(problems).map((id) => form.elements[id]);
    const say = (kind, text) => {
      status.className = `status ${kind}`;
      if (typeof text === "string") status.textContent = text;
      else status.replaceChildren(text);
    };
    form.noValidate = true;
    for (const f of fields) f.addEventListener("input", () => f.getAttribute("aria-invalid") === "true" && check(f));
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const wrong = fields.filter((f) => !check(f));
      if (wrong.length) {
        say("", "");
        wrong[0].focus();
        return;
      }
      button.disabled = true;
      button.textContent = "Sending";
      say("", "");
      try {
        const reply = await fetch(form.action, {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify(Object.fromEntries(new FormData(form))),
          signal: AbortSignal.timeout(15000),
        });
        if (!reply.ok) throw new Error(reply.status);
        form.reset();
        say("good", "Thank you. Your message was sent.");
      } catch {
        say("bad", document.getElementById("form-failed").content.cloneNode(true));
      }
      button.disabled = false;
      button.textContent = "Send message";
    });
  }
}
