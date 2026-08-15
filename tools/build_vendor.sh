#!/usr/bin/env sh
set -eu

# Rebuild the checked-in compatibility engine from the published, immutable
# npm artifact. Runtime users do not need Node.js; this is maintainer tooling.
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
work_dir=$(mktemp -d)
trap 'rm -rf -- "$work_dir"' EXIT HUP INT TERM

npm pack grok-mermaid@0.2.2 --pack-destination "$work_dir" >/dev/null
tar xzf "$work_dir/grok-mermaid-0.2.2.tgz" -C "$work_dir"

entry="$work_dir/vendor-entry.js"
printf '%s\n' \
  'import { diagramKind, render, sourceBox, toAnsi } from "./package/dist/index.js";' \
  'globalThis.GrokMermaid = { diagramKind, render, sourceBox, toAnsi };' \
  >"$entry"

(cd "$work_dir" && npm exec --yes --package=esbuild@0.28.2 -- \
  esbuild vendor-entry.js --bundle --format=iife --legal-comments=inline \
  --outfile="$repo_root/src/grok_mermaid/_vendor/grok-mermaid.js")
