// The runtime, Python modules and app code all come from this site.
// This worker receives save bytes by structured clone. No file is sent over HTTP.
'use strict';
importScripts('runtime/pyodide.js');
let runtime;
async function boot() {
  const base = new URL('runtime/', self.location.href).href;
  const py = await loadPyodide({ indexURL: base });
  const load = async (path, type) => {
    const response = await fetch(path);
    if (!response.ok) throw new Error('runtime');
    return response[type]();
  };
  const [source, engine] = await Promise.all([
    load('bridge.py', 'text'),
    load('engine.zip', 'arrayBuffer'),
    py.loadPackage(['sqlite3', 'ssl', 'hashlib', 'cryptography', 'lzma']),
  ]);
  py.unpackArchive(new Uint8Array(engine), 'zip', { extractDir: '/app' });
  py.runPython(source);
  runtime = py.globals.get('invoke');
}
const ready = boot();
let queue = Promise.resolve();
self.onmessage = ({ data: { id, op, opts, bytes, template } }) => {
  queue = queue.then(async () => {
    try {
      await ready;
      const result = runtime(op, JSON.stringify(opts), bytes || new Uint8Array(), template || null);
      let parts;
      try {
        parts = result.toJs();
      } finally {
        result.destroy();
      }
      const meta = JSON.parse(parts.shift());
      const files = parts.map((x) => new Uint8Array(x));
      self.postMessage(
        { id, meta, files },
        files.map((x) => x.buffer),
      );
    } catch (e) {
      self.postMessage({ id, meta: { error: runtime ? 'invalid_file' : 'boot_failed' } });
    }
  });
};
