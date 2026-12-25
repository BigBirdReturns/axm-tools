/* Lazy access to the retained public BPI 2019 orders. Classifications come from PurchaseFlow. */
(function(root) {
"use strict";
const defaultEngine = root.PurchaseFlow || (typeof module !== "undefined" && module.exports ? require("./purchase-flow.js") : null);
class RealOrders {
  constructor(baseURL = "assets/real-orders/", engine = defaultEngine) {
    if (!engine) throw new Error("Load purchase-flow.js before real-orders.js.");
    this.engine = engine;
    const origin = typeof document !== "undefined" ? document.baseURI : (root.location ? root.location.href : "http://localhost/");
    this.baseURL = new URL(baseURL.endsWith("/") ? baseURL : baseURL + "/", origin);
    this._manifest = null; this._queue = null; this._search = null; this._shards = new Map();
  }
  _url(path) {
    if (!/^[a-zA-Z0-9._/-]+$/.test(path) || path.includes("..") || path.startsWith("/")) throw new Error("Invalid order asset address.");
    return new URL(path, this.baseURL).href;
  }
  async manifest() {
    if (!this._manifest) this._manifest = (async () => {
      const response = await fetch(this._url("manifest.json"));
      if (!response.ok) throw new Error("The order manifest could not be loaded (" + response.status + ").");
      const value = await response.json();
      if (value.schema !== "axm.public-orders-manifest/1" || !Array.isArray(value.shards)) throw new Error("Unexpected order manifest.");
      return value;
    })().catch(error => { this._manifest = null; throw error; });
    return this._manifest;
  }
  async _asset(descriptor) {
    const response = await fetch(this._url(descriptor.path));
    if (!response.ok) throw new Error("Order records could not be loaded (" + response.status + ").");
    let bytes = new Uint8Array(await response.arrayBuffer());
    if (bytes[0] === 31 && bytes[1] === 139) {
      if (typeof DecompressionStream === "undefined") throw new Error("This browser cannot open compressed records. Use a current browser.");
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
      bytes = new Uint8Array(await new Response(stream).arrayBuffer());
    }
    if (bytes.byteLength !== descriptor.uncompressedBytes) throw new Error("The order file is incomplete.");
    const text = new TextDecoder("utf-8", {fatal:true}).decode(bytes);
    let actual;
    if (root.crypto && root.crypto.subtle) {
      const hash = await root.crypto.subtle.digest("SHA-256", bytes);
      actual = [...new Uint8Array(hash)].map(x => x.toString(16).padStart(2,"0")).join("");
    } else actual = this.engine.sha256(text);
    if (actual !== descriptor.sha256) throw new Error("The order file differs from the retained source.");
    return JSON.parse(text);
  }
  async queue() {
    if (!this._queue) this._queue = (async () => {
      const m = await this.manifest(), q = await this._asset(m.queue);
      if (q.schema !== "axm.public-orders-queue/1" || q.asOf !== m.asOf) throw new Error("Unexpected review queue.");
      return q;
    })().catch(error => { this._queue = null; throw error; });
    return this._queue;
  }
  async search(query, limit = 50) {
    if (!this._search) this._search = (async () => {
      const m = await this.manifest(), s = await this._asset(m.search);
      if (s.schema !== "axm.public-orders-search/1") throw new Error("Unexpected order index.");
      return s.ids;
    })().catch(error => { this._search = null; throw error; });
    const all = await this._search, q = String(query || "").trim();
    const cap = Math.max(1, Math.min(200, Number(limit) || 50));
    const ids = []; let total = 0;
    if (!q) return {ids,total};
    for (const id of all) if (id.includes(q)) { total++; if (ids.length < cap) ids.push(id); }
    return {ids,total};
  }
  async _shard(descriptor) {
    if (!this._shards.has(descriptor.path)) {
      const promise = this._asset(descriptor).then(s => {
        if (s.schema !== "axm.public-orders-shard/1") throw new Error("Unexpected order shard.");
        return s;
      }).catch(error => { this._shards.delete(descriptor.path); throw error; });
      this._shards.set(descriptor.path, promise);
      if (this._shards.size > 8) this._shards.delete(this._shards.keys().next().value);
    }
    return this._shards.get(descriptor.path);
  }
  async load(identity) {
    const id = String(identity || "").trim();
    if (!/^[0-9]+_[0-9]+$/.test(id)) throw new Error("Choose an order line using its document and item ID.");
    const m = await this.manifest();
    let lo = 0, hi = m.shards.length;
    while (lo < hi) { const mid = (lo + hi) >>> 1; if (m.shards[mid].lastId < id) lo = mid + 1; else hi = mid; }
    const descriptor = m.shards[lo];
    if (!descriptor || descriptor.firstId > id) throw new Error("That order line is not in the published record set.");
    const shard = await this._shard(descriptor);
    if (shard.asOf !== m.asOf) throw new Error("Order snapshot differs from the manifest.");
    const row = shard.records.find(r => r.trace.id === id);
    if (!row) throw new Error("That order line is not in the published record set.");
    const caseRecord = this.engine.sourceBpi2019.buildCase(row.trace, m.asOf);
    if (caseRecord.sha256 !== row.retained.caseSha256) throw new Error("Order source does not match its retained identity.");
    const result = this.engine.run(caseRecord);
    if (result.sha256 !== row.retained.runSha256) throw new Error("Order replay differs from its retained result.");
    return {trace:row.trace, retained:row.retained, case:caseRecord, result};
  }
}
if (typeof module !== "undefined" && module.exports) module.exports = RealOrders;
else root.RealOrders = RealOrders;
})(typeof globalThis !== "undefined" ? globalThis : this);
