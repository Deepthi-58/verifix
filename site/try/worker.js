// Python in the background, so that the page never freezes. The pasted code stays in this browser.
const CDN = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const WHEELS = ["pytest-9.0.2", "pluggy-1.6.0", "iniconfig-2.3.0", "packaging-26.1", "pygments-2.20.0"];

const ready = (async () => {
  const { loadPyodide } = await import(`${CDN}pyodide.mjs`);
  const py = await loadPyodide({ indexURL: CDN });
  await py.loadPackage(WHEELS.map((w) => `${CDN}${w}-py3-none-any.whl`), { messageCallback() {} });
  py.FS.mkdir("/verifix");
  for (const name of ["detectors.py", "check.py"]) {
    const reply = await fetch(new URL(name, import.meta.url), { cache: "no-cache" });
    if (!reply.ok) throw new Error(`${name}: ${reply.status}`);
    py.FS.writeFile(`/verifix/${name}`, await reply.text());
  }
  py.runPython("import sys; sys.path.insert(0, '/verifix'); import check, pytest");
  return py;
})();

ready.then(() => postMessage({ type: "ready" }), (e) => postMessage({ type: "offline", text: String(e) }));

onmessage = async ({ data }) => {
  const py = await ready;
  const answer = py.pyimport("check").answer;
  try {
    postMessage({ type: "answer", ...JSON.parse(answer(JSON.stringify(data.given), data.run)) });
  } catch (e) {
    postMessage({ type: "crash", text: String(e) });
  }
};
