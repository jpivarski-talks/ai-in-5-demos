// Runs the current GRU translator (demo4-attention/seq2seq.js) in Node on the given sentences
// and prints {sentence: {fr, src, tgt, att}} as JSON. Usage: node prep/winograd/gru_reference.js "S1" "S2" ...
const fs = require("fs"), path = require("path");
const P = path.join(__dirname, "../../demo4-attention/");
require(P + "seq2seq.js");
const m = P + "model/", b = fs.readFileSync(m + "weights.bin");
const tr = new Seq2Seq.Translator(JSON.parse(fs.readFileSync(m + "manifest.json")),
  b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength),
  JSON.parse(fs.readFileSync(m + "vocab_en.json")), JSON.parse(fs.readFileSync(m + "vocab_fr.json")));
const out = {};
for (const s of process.argv.slice(2)) {
  const r = tr.translate(s);
  out[s] = { fr: Seq2Seq.detokenizeFr(r.tgtCased), src: r.src, tgt: r.tgt, att: r.att.map((row) => Array.from(row, (v) => +v.toFixed(3))) };
}
console.log(JSON.stringify(out, null, 1));
