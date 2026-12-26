#!/usr/bin/env bash
set -euo pipefail

# git diff omits untracked replacement pages when a generated route changes.
# Porcelain includes those pages, deletions, staged changes and working-tree edits.
changes=$(git status --porcelain=v1 --untracked-files=all -- src/content/docs)
if [[ -n "$changes" ]]; then
  git diff -- src/content/docs
  git diff --cached -- src/content/docs
  printf '%s\n' "$changes"
  printf '%s\n' \
    'DRIFT: a committed generated page is not what the generator writes from the newest sources.' \
    'Run bash .github/docs-corpus/regenerate.sh and commit all it writes, or leave the generated pages as they are.'
  exit 1
fi
printf '%s\n' 'content: committed tree matches the newest sources (regeneration is a no-op).'
