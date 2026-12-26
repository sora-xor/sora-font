# HarfBuzz WebAssembly for Sora KR

The offline PDF editor uses the unmodified `dist/harfbuzz.wasm` and `dist/harfbuzz-subset.wasm` from the npm package [harfbuzzjs 1.6.4](https://www.npmjs.com/package/harfbuzzjs/v/1.6.4). The binaries are bundled at build time so the editor works offline. They provide text shaping and font subsetting. See LICENSE and COPYING.harfbuzz for the notices included in the editor.

To refresh these files, install the pinned npm version with `npm install --no-save --ignore-scripts --prefix .build/pdf-deps harfbuzzjs@1.6.4` and copy the two binaries and the package license. Check the hashes with `shasum -a 256 -c SHA256SUMS` in this directory.
