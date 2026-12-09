#!/usr/bin/env node
// Checks the tar build that @capacitor/cli actually loads.
//
// package.json overrides tar (the CLI asks for ^7.5.3, and every 7.x release
// is affected by GHSA advisories that are fixed only in 8.x). The CLI uses tar
// for one thing: tar.extract({ file, cwd }) on its bundled templates
// (util/template.js for `cap add` and util/spm.js for the iOS SPM project).
// This script resolves tar the same way the CLI does, extracts every bundled
// template into a temp dir, and fails if:
//   - the resolved tar is older than the fixed release (MIN_TAR),
//   - an archive entry is missing after extraction or has the wrong size,
//   - anything lands outside the extraction directory.
// Run: npm run check:tar (CI runs it after npm ci).
import { createRequire } from "node:module";
import { lstatSync, mkdtempSync, readdirSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative, resolve, sep } from "node:path";

const MIN_TAR = [8, 0, 2]; // highest "first patched" among the open advisories

const require = createRequire(import.meta.url);
const cliDir = resolve(require.resolve("@capacitor/cli/package.json"), "..");
const cliRequire = createRequire(join(cliDir, "dist", "util", "template.js"));
const tarPkgPath = cliRequire.resolve("tar/package.json");
const { version } = cliRequire(tarPkgPath);
const tar = cliRequire("tar");

const failures = [];
const cmp = (a, b) => {
  for (let i = 0; i < 3; i++) if (a[i] !== b[i]) return a[i] - b[i];
  return 0;
};
const parsed = version.split(/[.-]/).slice(0, 3).map(Number);
if (cmp(parsed, MIN_TAR) < 0) {
  failures.push(`tar ${version} (from ${relative(process.cwd(), tarPkgPath)}) is older than ${MIN_TAR.join(".")}`);
}
if (typeof tar.extract !== "function" || typeof tar.list !== "function") {
  failures.push(`tar ${version} does not export extract() and list(); @capacitor/cli calls tar.extract`);
}

const assets = join(cliDir, "assets");
const archives = readdirSync(assets).filter((f) => f.endsWith(".tar.gz") || f.endsWith(".tgz"));
if (archives.length === 0) failures.push(`no bundled templates found in ${assets}`);

let entries = 0;
for (const name of archives) {
  const file = join(assets, name);
  const listed = new Map();
  await tar.list({
    file,
    onReadEntry: (e) => {
      if (e.type === "File" || e.type === "OldFile") listed.set(e.path.replace(/\/+$/, ""), e.size);
    },
  });
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "cap-tpl-")));
  try {
    await tar.extract({ file, cwd: dir });
    for (const [path, size] of listed) {
      const target = resolve(dir, path);
      if (!(target + sep).startsWith(dir + sep)) {
        failures.push(`${name}: entry ${path} resolves outside the extraction dir`);
        continue;
      }
      let st;
      try {
        st = lstatSync(target);
      } catch {
        failures.push(`${name}: ${path} was not extracted`);
        continue;
      }
      if (!st.isFile() || st.size !== size) failures.push(`${name}: ${path} extracted as ${st.size} bytes, archive says ${size}`);
    }
    entries += listed.size;
    console.log(`ok  ${name}: ${listed.size} files`);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

if (failures.length) {
  for (const f of failures) console.error(`FAIL ${f}`);
  process.exit(1);
}
console.log(`tar ${version}: ${archives.length} Capacitor templates, ${entries} files extracted intact`);
