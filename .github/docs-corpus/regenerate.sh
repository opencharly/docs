#!/usr/bin/env bash
# Write the generated half of the site into src/content/docs, from the newest state of its sources:
# the default branches of charly, the umbrella, the marketplace and the generator. They are cloned into a
# directory of their own, which is removed at the end.
set -euo pipefail

work=$(mktemp -d "${TMPDIR:-/var/tmp}/docs-sources.XXXXXX")
trap 'rm -rf "$work"' EXIT
site=$(git rev-parse --show-toplevel)
org=https://github.com/opencharly

git clone --quiet --recurse-submodules "$org/charly.git" "$work/charly"
git clone --quiet --depth 1 "$org/opencharly.git" "$work/umbrella"
git clone --quiet --depth 1 "$org/marketplace.git" "$work/marketplace"
git clone --quiet --depth 1 "$org/plugin-docs.git" "$work/plugin-docs"
for source in charly umbrella marketplace plugin-docs; do
  printf '%-12s %s\n' "$source" "$(git -C "$work/$source" rev-parse HEAD)"
done

(cd "$work/plugin-docs/candy/plugin-docs" && go build -o "$work/generator" ./cmd/serve)
cd "$work/charly"
"$work/generator" generate \
  --root "$work/charly" \
  --narrative "$work/umbrella" \
  --plugins "$work/marketplace" \
  --releases "$work/releases.tsv" --refresh-releases \
  --out "$site/src/content/docs"
