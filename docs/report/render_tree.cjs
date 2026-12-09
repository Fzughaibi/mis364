// Reads Graphviz DOT on stdin and prints SVG (uses @viz-js/viz, no system Graphviz needed).
const { instance } = require("@viz-js/viz");
let dot = "";
process.stdin.on("data", (c) => (dot += c));
process.stdin.on("end", async () => {
  const viz = await instance();
  process.stdout.write(viz.renderString(dot, { format: "svg" }));
});
