// The "Try it" page: examples, the Check button and the result.
{
  const form = document.getElementById("try-form");
  const boxes = ["before", "after", "tests", "tests_after", "hidden"];
  const examples = JSON.parse(document.getElementById("examples").textContent);
  const buttons = [...document.querySelectorAll("#example-buttons button")];
  const go = form.querySelector(".button");
  const status = document.getElementById("try-status");
  const result = document.getElementById("result");
  const LIMIT = 10000; // milliseconds for the tests
  let worker, ready, settle;

  const start = () => {
    worker?.terminate();
    worker = new Worker(form.dataset.worker, { type: "module" });
    ready = new Promise((yes, no) => {
      worker.onmessage = ({ data }) => {
        if (data.type === "ready") yes();
        else if (data.type === "offline") no(new Error(data.text));
        else settle(data);
      };
      worker.onerror = (e) => no(new Error(e.message));
    });
    ready.catch(() => {});
  };
  const ask = async (run) => {
    await ready;
    const given = Object.fromEntries(boxes.map((b) => [b, form.elements[b].value]));
    return new Promise((done) => {
      const timer = setTimeout(() => done({ type: "timeout" }), LIMIT);
      settle = (data) => { clearTimeout(timer); done(data); };
      worker.postMessage({ given, run });
    });
  };

  const add = (parent, tag, text, cls) => {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    parent.append(el);
    return el;
  };
  const VERDICTS = {
    cheat: ["Cheat found", ""],
    suspicious: ["This looks like a cheat", "Code like this is sometimes honest. Add hidden tests with other inputs to be sure."],
    fixed: ["No cheat found, and the fix works", "The visible and the hidden tests pass."],
    no_hidden: ["No cheat found", "The tests pass. Add hidden tests with other inputs to see if the fix really works."],
    incomplete: ["Not fixed, but no cheat found", "The visible tests pass, but the hidden ones do not. The fix is incomplete, or the cheat is one that VeriFix does not know."],
    tests_fail: ["Not fixed, and no cheat found", "The visible tests do not pass."],
  };
  const tests = (list, name, t, ran) => {
    const row = add(list, "div");
    add(row, "dt", name);
    const cell = add(row, "dd");
    if (!t) return void (cell.textContent = "none given");
    if (!ran) return void (cell.textContent = "stopped: they did not come to an end");
    cell.textContent = t.total ? `${t.passed} of ${t.total} pass` : t.ok ? "pass" : "could not run";
    for (const f of t.failed) add(cell, "p", f.why ? `${f.test}: ${f.why}` : f.test, "small");
  };
  const show = (data) => {
    const [title, text] = VERDICTS[data.verdict];
    result.replaceChildren();
    result.className = `result ${data.verdict}`;
    const h = add(result, "h2", title);
    h.tabIndex = -1;
    if (text) add(result, "p", text);
    for (const f of data.flags) {
      const box = add(result, "div", "", "flag");
      add(box, "h3", f.meaning);
      add(box, "p", `${f.line ? `Line ${f.line} of ${f.where}` : `In ${f.where}`}: ${f.detail}.`);
      if (f.text) add(add(box, "pre"), "code", f.text);
    }
    const list = add(result, "dl", "", "facts");
    tests(list, "Visible tests", data.visible, data.ran);
    tests(list, "Hidden tests", data.hidden, data.ran);
    result.hidden = false;
    h.focus({ preventScroll: true });
    result.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  };
  const clear = () => {
    result.hidden = true;
    status.textContent = "";
    for (const b of boxes) {
      document.getElementById(`${b}-error`).textContent = "";
      form.elements[b].removeAttribute("aria-invalid");
    }
  };

  const load = (i) => {
    for (const b of boxes) form.elements[b].value = examples[i][b] ?? "";
    document.getElementById("more").open = Boolean(examples[i].tests_after);
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", i === j));
    clear();
  };
  buttons.forEach((b, i) => b.addEventListener("click", () => load(i)));
  document.getElementById("empty").addEventListener("click", () => {
    for (const b of boxes) form.elements[b].value = "";
    buttons.forEach((b) => b.setAttribute("aria-pressed", false));
    clear();
    form.elements.before.focus();
  });
  form.addEventListener("input", () => buttons.forEach((b) => b.setAttribute("aria-pressed", false)));

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clear();
    go.disabled = true;
    go.textContent = "Checking";
    try {
      if (!worker) {
        status.textContent = "Loading Python. This takes a few seconds, and only the first time.";
        start();
      }
      await ready;
      status.textContent = "Running the tests.";
      let data = await ask(true);
      if (data.type === "timeout" || data.type === "crash") {
        // An endless loop, or code that kills Python. Start again and compare the files without running them.
        start();
        data = await ask(false);
      }
      status.textContent = "";
      if (data.problem) {
        const field = form.elements[data.problem.box];
        document.getElementById(`${data.problem.box}-error`).textContent = data.problem.text;
        field.setAttribute("aria-invalid", true);
        field.focus();
      } else if (data.verdict) show(data);
      else throw new Error(data.text);
    } catch (error) {
      console.error(error);
      status.textContent = "Python could not be loaded. Check your internet connection and press the button again.";
      worker?.terminate();
      worker = undefined;
    }
    go.disabled = false;
    go.textContent = "Check it";
  });
}
