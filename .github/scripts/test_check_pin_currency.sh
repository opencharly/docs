#!/usr/bin/env bash
# test_check_pin_currency.sh — prove the currency REPORT is right, on fixtures.
#
# The report is the control that stops the NEXT drift: the drift gate cannot see
# a stale pin (the pinned sources regenerate their own old pages perfectly), so
# the workflow asks the second question and answers it. A report nobody checked
# is a comment, so every state the report can name is built here as a fixture
# and asserted EXACTLY:
#
#   1. the pin is at the corpus's merged main      -> "cur — at ...'s merged main"
#   2. the pin is behind it                          -> "behind — N commit(s) behind ..."
#   3. the pin is not on the corpus's main line    -> "not-on-the-served-line ..."
#   4. the corpus has no checkout here               -> "unreadable — ..."
#   5. the superproject records no gitlink           -> "unreadable — ... no gitlink ..."
#   6. the corpus's remote main cannot be fetched  -> "unreadable — ..."
#   7. the corpus's history is shallow and cannot
#      be deepened                                    -> "undecidable — ..."
#   8. the corpus is a DEPTH-1 checkout at a pin
#      that IS behind — the shape CI has            -> "behind — 2 commit(s) ..."
#   9. a CI-TIME pin at its producer's merged main   -> "cur — ..."
#  10. a CI-TIME pin behind its producer's main      -> "behind — N commit(s) ..."
#  11. the workflow records no pin for a producer    -> "unreadable — ... not recorded ..."
#  12. the producer's repository cannot be cloned    -> "unreadable — ... could not be cloned ..."
#  13. the CI-TIME pin is not in the history        -> "unreadable — ... not in ...'s history ..."
#  14. all three pins recorded -> EXACTLY three lines, one per pinned input.
#  15. an umbrella pin behind by commits that touch no root document -> a pointer advance
#  16. an umbrella pin behind by a commit that touches a root document -> a regeneration with content
#  17. the generator's tag is at, and behind, the generator's newest release
#  18. the release lock names repositories at, and behind, their newest release
#  19. no generator tag and no lock recorded -> "unreadable" lines, exit 0
#  20. a lock that names no repository -> "unreadable", exit 0
#
# Fixture 8 is the one that earns the rest: a depth-1 history cannot answer the
# ancestry question, so a report that judged from it would state a FALSE state —
# a divergence for a pin that is merely behind, with a wrong commit count. The
# checkout in CI IS a depth-1 clone (actions/checkout's `submodule update
# --depth=<fetch-depth>`, default 1), so this fixture is the CI shape, and the
# report must answer it truthfully.
#
# Fixture 14 is the one that keeps the report honest about its SCOPE: the whole
# point of this report is that it watches EVERY pinned input, so a change that
# quietly stopped reporting one of them would leave the site exactly as
# unobserved as it was before this report existed, with every other fixture
# still green.
#
# And the property that makes the report a report and NOT a gate: it exits 0 in
# EVERY case, including the squash-advance. A report that could fail a build
# would be a gate, and gating here would be red on every push until somebody ran
# the regeneration PR.
set -u

here=$(cd "$(dirname "$0")" && pwd)
script="$here/check_pin_currency.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fails=0

pass() { echo "  PASS  $1"; }
fail() {
  fails=$((fails + 1))
  echo "  FAIL  $1"
}

# A producer origin with $2 commits on main (>= 1) and a divergent line on side.
mk_corpus() {
  local base=$1 n=$2 i
  mkdir -p "$base/work"
  git init --quiet -b main "$base/work"
  git -C "$base/work" config user.email test@example.invalid
  git -C "$base/work" config user.name test
  for i in $(seq 1 "$n"); do
    echo "$i" >"$base/work/f$i"
    git -C "$base/work" add "f$i"
    git -C "$base/work" commit -qm "commit $i"
  done
  git init --quiet --bare "$base/origin.git"
  # the bare origin's HEAD must name the branch the corpus publishes on, or a
  # clone of it checks out nothing
  git -C "$base/origin.git" symbolic-ref HEAD refs/heads/main
  git -C "$base/work" remote add origin "$base/origin.git"
  git -C "$base/work" push -q origin main
  git -C "$base/work" checkout -q -b side
  echo two >"$base/work/g"
  git -C "$base/work" add g
  git -C "$base/work" commit -qm side
  git -C "$base/work" push -q origin side
  git -C "$base/work" checkout -q main
}

# A superproject whose `marketplace` gitlink records the given commit.
mk_super() {
  local dir=$1 sha=$2
  mkdir -p "$dir"
  git init --quiet -b main "$dir"
  git -C "$dir" config user.email test@example.invalid
  git -C "$dir" config user.name test
  git -C "$dir" update-index --add --cacheinfo "160000,$sha,marketplace"
  git -C "$dir" commit -qm pin
}

# A superproject that records NO gitlink at all.
mk_super_without_pin() {
  local dir=$1
  mkdir -p "$dir"
  git init --quiet -b main "$dir"
  git -C "$dir" config user.email test@example.invalid
  git -C "$dir" config user.name test
  echo nothing >"$dir/readme"
  git -C "$dir" add readme
  git -C "$dir" commit -qm none
}

# A DEPTH-1 checkout of the corpus, sitting at $2 — the shape CI has.
# `file://` is required: a local-path clone ignores --depth.
mk_shallow_checkout() {
  local base=$1 pin=$2 out=$3
  git clone --quiet --depth 1 -b main "file://$base/origin.git" "$out"
  git -C "$out" fetch --quiet --depth 1 origin "$pin"
  git -C "$out" checkout --quiet "$pin"
}

# The workflow that RECORDS the CI-time pins — the same `env:` block the deploy
# reads. Written into the superproject, because that is where the report looks.
# An empty repo/pin pair is written as an empty value, which is what a
# workflow that records no pin for that producer holds.
mk_workflow() {
  local super=$1 charly_repo=$2 charly_pin=$3 umbrella_repo=$4 umbrella_pin=$5
  mkdir -p "$super/.github/workflows"
  cat >"$super/.github/workflows/deploy.yml" <<EOF
name: docs
on:
  push:
    branches: [main]
env:
  CHARLY_REPO: $charly_repo
  CHARLY_PIN: $charly_pin
  UMBRELLA_REPO: $umbrella_repo
  UMBRELLA_PIN: $umbrella_pin
jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 60
    steps:
      - name: only
        run: echo one
        timeout-minutes: 5
EOF
}

run_report() { # $1 = superproject dir; prints the report, returns its exit code
  local out rc
  out=$(bash "$script" "$1" 2>&1)
  rc=$?
  echo "$out"
  return $rc
}

assert_state() { # $1 label, $2 expected substring, $3 actual output, $4 exit code
  case "$3" in
    *"$2"*) pass "$1" ;;
    *)
      fail "$1 — the report does not name the expected state"
      echo "        expected to contain: $2"
      echo "        got: $3"
      ;;
  esac
  if [ "$4" = 0 ]; then
    pass "$1 — the report exits 0 (a report must never fail the build)"
  else
    fail "$1 — the report exited $4; it must exit 0 in every state"
  fi
}

# The report must NEVER name a state the pin contract does not have. The retired
# wording called a squash-advance a "divergence" and sent the reader after the
# wrong remedy: the producers are squash-merged, so a pin off the main line is
# a SQUASH-ADVANCE whose remedy is the same as `behind`'s. The fragments below
# are the instrument that detects the retired sentences; the retired sentences
# themselves live only in the pre-change tree, and the repo-wide sweep in the
# PR body greps for them and finds none.
assert_not_divergence() { # $1 label, $2 output
  case "$2" in
    *"divergence, not an advance"* | *"not an ancestor"*)
      fail "$1 — the report still names the retired divergence wording"
      echo "        got: $2"
      ;;
    *) pass "$1 — the report does not call a squash-advance a divergence" ;;
  esac
}

# Every pinned input the report watches must be REPORTED — a pin that is
# silently skipped is a pin nobody watches.
assert_reported() { # $1 label, $2 expected line prefix, $3 output
  if printf '%s\n' "$3" | grep -q "^$2"; then
    pass "$1"
  else
    fail "$1 — the report says nothing about this pin"
    echo "        expected a line starting: $2"
    echo "        got: $3"
  fi
}

# ── 1. the pin is at the corpus's merged main ──────────────────────────────────────
base="$tmp/a"
mk_corpus "$base" 1
one=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/a/super" "$one"
git clone --quiet -b main "$base/origin.git" "$tmp/a/super/marketplace"
out=$(run_report "$tmp/a/super")
rc=$?
assert_state "the pin is at the corpus's merged main" \
  "is cur — at the corpus's merged main (merged main: $one)" "$out" "$rc"
assert_not_divergence "the pin is at the corpus's merged main" "$out"

# ── 2. the pin is one commit behind the corpus's merged main ──────────────────────
base="$tmp/b"
mk_corpus "$base" 2
one=$(git -C "$base/work" rev-parse main~1)
mk_super "$tmp/b/super" "$one"
git clone --quiet -b main "$base/origin.git" "$tmp/b/super/marketplace"
out=$(run_report "$tmp/b/super")
rc=$?
assert_state "the pin is one commit behind" \
  "is behind — 1 commit(s) behind the corpus's merged main" "$out" "$rc"
assert_not_divergence "the pin is one commit behind" "$out"

# ── 3. the pin is not on the corpus's main line (a squash-advance) ─────────────────
base="$tmp/c"
mk_corpus "$base" 1
side=$(git -C "$base/work" rev-parse side)
mk_super "$tmp/c/super" "$side"
git clone --quiet -b main "$base/origin.git" "$tmp/c/super/marketplace"
out=$(run_report "$tmp/c/super")
rc=$?
assert_state "the pin is off the corpus's main line" \
  "is not-on-the-served-line — the pin is not on the corpus's main line" "$out" "$rc"
assert_not_divergence "the pin is off the corpus's main line" "$out"

# ── 4. the corpus has no checkout here ───────────────────────────────────────────
base="$tmp/d"
mk_corpus "$base" 1
one=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/d/super" "$one"
out=$(run_report "$tmp/d/super")
rc=$?
assert_state "the corpus is not materialized" \
  "is unreadable — the corpus has no checkout here" "$out" "$rc"

# ── 5. the superproject records no corpus gitlink ─────────────────────────────────
mk_super_without_pin "$tmp/e/super"
out=$(run_report "$tmp/e/super")
rc=$?
assert_state "the superproject records no corpus pin" \
  "is unreadable — the superproject records no gitlink for 'marketplace'" "$out" "$rc"

# ── 6. the corpus's remote main cannot be fetched ─────────────────────────────────
base="$tmp/f"
mk_corpus "$base" 1
one=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/f/super" "$one"
git clone --quiet -b main "$base/origin.git" "$tmp/f/super/marketplace"
# the remote is gone: the fetch of the corpus's merged main must fail
git -C "$tmp/f/super/marketplace" remote set-url origin "$tmp/f/gone.git"
out=$(run_report "$tmp/f/super")
rc=$?
assert_state "the corpus's remote main cannot be fetched" \
  "is unreadable — the corpus's remote main could not be fetched" "$out" "$rc"

# ── 7. the corpus's history is shallow and cannot be deepened ─────────────────────
base="$tmp/g"
mk_corpus "$base" 2
one=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/g/super" "$one"
mk_shallow_checkout "$base" "$one" "$tmp/g/super/marketplace"
git -C "$tmp/g/super/marketplace" remote set-url origin "$tmp/g/gone.git"
out=$(run_report "$tmp/g/super")
rc=$?
assert_state "the corpus's history is shallow and cannot be deepened" \
  "is undecidable — the corpus's history is shallow and could not be deepened" "$out" "$rc"

# ── 8. the corpus is a DEPTH-1 checkout at a pin that IS behind ───────────────────
# The CI shape. The pin is an ancestor of the corpus's merged main, so the report
# must say `behind` with the TRUE commit count — not a divergence, and not the
# wrong count a depth-1 history produces.
base="$tmp/h"
mk_corpus "$base" 3
one=$(git -C "$base/work" rev-parse main~2)
mk_super "$tmp/h/super" "$one"
mk_shallow_checkout "$base" "$one" "$tmp/h/super/marketplace"
out=$(run_report "$tmp/h/super")
rc=$?
assert_state "the corpus is a depth-1 checkout at a pin that is behind" \
  "is behind — 2 commit(s) behind the corpus's merged main" "$out" "$rc"
assert_not_divergence "the corpus is a depth-1 checkout at a pin that is behind" "$out"

# ── 9. a CI-TIME pin at its producer's merged main ────────────────────────────────
# The corpus pin is `cur`, and so is the charly pin — the report names BOTH, one
# line each, in the same vocabulary.
base="$tmp/i"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_corpus "$tmp/i/charly" 1
charly_pin=$(git -C "$tmp/i/charly/work" rev-parse main)
mk_super "$tmp/i/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/i/super/marketplace"
mk_workflow "$tmp/i/super" "$tmp/i/charly/origin.git" "$charly_pin" "" ""
out=$(run_report "$tmp/i/super")
rc=$?
assert_state "the CI-time charly pin is at its producer's merged main" \
  "charly pin: $charly_pin is cur — at charly's merged main (merged main: $charly_pin)" "$out" "$rc"
assert_reported "the corpus pin is reported alongside it" "corpus pin: " "$out"
assert_not_divergence "the CI-time charly pin is at its producer's merged main" "$out"

# ── 10. a CI-TIME pin behind its producer's merged main ───────────────────────────
base="$tmp/j"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_corpus "$tmp/j/umbrella" 3
umbrella_pin=$(git -C "$tmp/j/umbrella/work" rev-parse main~2)
mk_super "$tmp/j/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/j/super/marketplace"
mk_workflow "$tmp/j/super" "" "" "$tmp/j/umbrella/origin.git" "$umbrella_pin"
out=$(run_report "$tmp/j/super")
rc=$?
assert_state "the CI-time umbrella pin is behind its producer's merged main" \
  "umbrella pin: $umbrella_pin is behind — 2 commit(s) behind the umbrella's merged main" "$out" "$rc"
assert_reported "the charly pin is reported even when it records none" "charly pin: " "$out"
assert_not_divergence "the CI-time umbrella pin is behind its producer's merged main" "$out"

# ── 11. the workflow records no pin for a producer ─────────────────────────────────
base="$tmp/k"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/k/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/k/super/marketplace"
mk_workflow "$tmp/k/super" "" "" "" ""
out=$(run_report "$tmp/k/super")
rc=$?
assert_state "the workflow records no charly pin" \
  "charly pin: (no pin) is unreadable — charly's pin is not recorded in" "$out" "$rc"
assert_state "the workflow records no umbrella pin" \
  "umbrella pin: (no pin) is unreadable — the umbrella's pin is not recorded in" "$out" "$rc"

# ── 12. the producer's repository cannot be cloned ─────────────────────────────────
base="$tmp/l"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/l/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/l/super/marketplace"
mk_workflow "$tmp/l/super" "$tmp/l/gone.git" "0000000000000000000000000000000000000000" "" ""
out=$(run_report "$tmp/l/super")
rc=$?
assert_state "the producer's repository cannot be cloned" \
  "charly pin: 0000000000000000000000000000000000000000 is unreadable — charly's repository could not be cloned" "$out" "$rc"

# ── 13. the CI-TIME pin is not in the producer's history ──────────────────────────
# "not an ancestor" and "not here" are different facts, and only one of them is
# a state: a pin that is not in the history at all must not be reported as a
# squash-advance.
base="$tmp/m"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_corpus "$tmp/m/charly" 1
mk_super "$tmp/m/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/m/super/marketplace"
mk_workflow "$tmp/m/super" "$tmp/m/charly/origin.git" \
  "1111111111111111111111111111111111111111" "" ""
out=$(run_report "$tmp/m/super")
rc=$?
assert_state "the CI-time pin is not in the producer's history" \
  "is unreadable — the pinned commit is not in charly's history" "$out" "$rc"

# ── 14. every pinned input is reported, one line each ─────────────────────────────
# The report's whole claim is that it watches EVERY pinned input the site
# consumes. A change that stopped reporting one of them would leave the site as
# unobserved as it was before this report existed — with every other fixture
# still green — so the COUNT is asserted here, not just the states.
base="$tmp/n"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_corpus "$tmp/n/charly" 1
charly_pin=$(git -C "$tmp/n/charly/work" rev-parse main)
mk_corpus "$tmp/n/umbrella" 1
umbrella_pin=$(git -C "$tmp/n/umbrella/work" rev-parse main)
mk_super "$tmp/n/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/n/super/marketplace"
mk_workflow "$tmp/n/super" "$tmp/n/charly/origin.git" "$charly_pin" \
  "$tmp/n/umbrella/origin.git" "$umbrella_pin"
out=$(run_report "$tmp/n/super")
rc=$?
lines=$(printf '%s\n' "$out" | grep -c " pin: ")
if [ "$lines" = 3 ]; then
  pass "the report names all three pinned inputs — one line each"
else
  fail "the report names $lines pinned inputs; it must name all three"
  echo "        got: $out"
fi
assert_reported "the corpus pin is reported" "corpus pin: " "$out"
assert_reported "the charly pin is reported" "charly pin: " "$out"
assert_reported "the umbrella pin is reported" "umbrella pin: " "$out"

# ── 15. an umbrella pin behind by commits that touch no root document ─────────────
base="$tmp/o"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_corpus "$tmp/o/umbrella" 3
umbrella_pin=$(git -C "$tmp/o/umbrella/work" rev-parse main~2)
mk_super "$tmp/o/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/o/super/marketplace"
mk_workflow "$tmp/o/super" "" "" "$tmp/o/umbrella/origin.git" "$umbrella_pin"
out=$(run_report "$tmp/o/super")
rc=$?
assert_state "missed umbrella commits that touch no root document" \
  "umbrella missed commits: 2 changed path(s), none a root document the site publishes — the advance is a pointer advance and the pages do not change" "$out" "$rc"

# ── 16. an umbrella pin behind by a commit that touches a root document ──────────
base="$tmp/p"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_corpus "$tmp/p/umbrella" 1
umbrella_pin=$(git -C "$tmp/p/umbrella/work" rev-parse main)
echo changed >"$tmp/p/umbrella/work/SOUL.md"
git -C "$tmp/p/umbrella/work" add SOUL.md
git -C "$tmp/p/umbrella/work" commit -qm "soul"
git -C "$tmp/p/umbrella/work" push -q origin main
mk_super "$tmp/p/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/p/super/marketplace"
mk_workflow "$tmp/p/super" "" "" "$tmp/p/umbrella/origin.git" "$umbrella_pin"
out=$(run_report "$tmp/p/super")
rc=$?
assert_state "a missed umbrella commit that touches a root document" \
  "umbrella missed commits: 1 changed path(s), root document(s) the site publishes among them: SOUL.md — the advance is a regeneration with content" "$out" "$rc"

# ── 17. the generator's tag at, and behind, its newest release ───────────────────
# The tag class is judged by the newest RELEASE the remote serves, never by ancestry.
base="$tmp/q"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/q/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/q/super/marketplace"
mk_workflow "$tmp/q/super" "" "" "" ""
mk_corpus "$tmp/q/plugin-docs" 1
git -C "$tmp/q/plugin-docs/work" tag v2026.100.0100
git -C "$tmp/q/plugin-docs/work" tag v2026.200.0100
git -C "$tmp/q/plugin-docs/work" push -q origin v2026.100.0100 v2026.200.0100
printf '      - name: Fetch the pinned docs generator\n        run: git clone --depth 1 --branch v2026.200.0100 %s .docs-generator\n' \
  "$tmp/q/plugin-docs/origin.git" >>"$tmp/q/super/.github/workflows/deploy.yml"
out=$(run_report "$tmp/q/super")
rc=$?
assert_state "the generator's tag is at its newest release" \
  "generator release: v2026.200.0100 is cur — at the generator's newest release (newest release: v2026.200.0100)" "$out" "$rc"
sed -i 's/--branch v2026.200.0100/--branch v2026.100.0100/' "$tmp/q/super/.github/workflows/deploy.yml"
out=$(run_report "$tmp/q/super")
rc=$?
assert_state "the generator's tag is behind its newest release" \
  "generator release: v2026.100.0100 is behind — the generator has a newer release; an advance available NOW (a pin-bump PR in this repo) (newest release: v2026.200.0100)" "$out" "$rc"

# ── 18. the release lock at, and behind, the newest release of each repository ────
# git's own url rewrite sends https://github.com/ to the fixture remotes, so the
# report runs unchanged.
base="$tmp/r"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/r/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/r/super/marketplace"
mk_workflow "$tmp/r/super" "" "" "" ""
mkdir -p "$tmp/r/remote/opencharly" "$tmp/r/super/.github/docs-corpus"
mk_corpus "$tmp/r/foo" 1
git -C "$tmp/r/foo/work" tag v2026.1.1
git -C "$tmp/r/foo/work" tag v2026.2.2
git -C "$tmp/r/foo/work" push -q origin v2026.1.1 v2026.2.2
cp -r "$tmp/r/foo/origin.git" "$tmp/r/remote/opencharly/foo.git"
printf '# a comment\ngithub.com/opencharly/foo\tv2026.2.2\n' >"$tmp/r/super/.github/docs-corpus/releases.tsv"
run_with_remotes() { # $1 = superproject dir, $2 = remote base; prints the report, returns its exit code
  local out rc
  out=$(GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0="url.file://$2/github.com/.insteadOf" GIT_CONFIG_VALUE_0="https://github.com/" bash "$script" "$1" 2>&1)
  rc=$?
  echo "$out"
  return $rc
}
mkdir -p "$tmp/r/remote/github.com"
mv "$tmp/r/remote/opencharly" "$tmp/r/remote/github.com/opencharly"
out=$(run_with_remotes "$tmp/r/super" "$tmp/r/remote")
rc=$?
assert_state "the release lock is at the newest release of every repository" \
  "release lock: 1 repositories, all at their newest release" "$out" "$rc"
printf 'github.com/opencharly/foo\tv2026.1.1\n' >"$tmp/r/super/.github/docs-corpus/releases.tsv"
out=$(run_with_remotes "$tmp/r/super" "$tmp/r/remote")
rc=$?
assert_state "the release lock is behind a repository's newest release" \
  "release lock: 1 repositories, 1 behind their newest release, 0 unreadable; the first behind: github.com/opencharly/foo v2026.1.1 v2026.2.2" "$out" "$rc"

# ── 19. neither a generator tag nor a lock is recorded ────────────────────────────
base="$tmp/s"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/s/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/s/super/marketplace"
mk_workflow "$tmp/s/super" "" "" "" ""
out=$(run_report "$tmp/s/super")
rc=$?
assert_state "no generator tag is recorded" "generator release: (no tag) is unreadable" "$out" "$rc"
assert_state "no release lock is recorded" "release lock: (no lock) is unreadable" "$out" "$rc"

# ── 20. a lock that names no repository ──────────────────────────────────────────
base="$tmp/t"
mk_corpus "$base" 1
corpus_pin=$(git -C "$base/work" rev-parse main)
mk_super "$tmp/t/super" "$corpus_pin"
git clone --quiet -b main "$base/origin.git" "$tmp/t/super/marketplace"
mk_workflow "$tmp/t/super" "" "" "" ""
mkdir -p "$tmp/t/super/.github/docs-corpus"
printf '# only a comment\n' >"$tmp/t/super/.github/docs-corpus/releases.tsv"
out=$(run_report "$tmp/t/super")
rc=$?
assert_state "a lock that names no repository" "release lock: (empty) is unreadable" "$out" "$rc"

if [ "$fails" -ne 0 ]; then
  echo "test_check_pin_currency: FAIL ($fails)"
  exit 1
fi
echo "test_check_pin_currency: OK (every state is reported, and none of them fails)"
exit 0
