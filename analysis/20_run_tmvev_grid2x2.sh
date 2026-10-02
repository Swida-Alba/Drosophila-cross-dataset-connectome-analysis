#!/usr/bin/env bash
# 20 — run the TM VEV 2x2: {banc_v888, male-cns:v1.0} x {curated, full}, family mode.
#
# Why a shell script here and not DROCAT's scripts/maintenance/run_tmvev_matrix.sh: that runner
# forwards only --source/--target/--types/--mode/--label/--output-dir. --route-scope is the whole
# point of this grid, and teaching the matrix script about it is a DROCAT change that does not
# belong to an article session (AGENTS.md SS1). Naming exception: SS4 says analysis/ holds NN_topic.py;
# this is the operation's runner, so it carries the same number as the record that cites it.
#
# Pre-flight, per cell (the lesson of the 09-27 queue, whose cells spanned five heads while a
# sibling session edited the mapper): wait for a quiet tree, then record DROCAT's HEAD and dirty
# count beside every cell. A head that moves mid-queue is logged LOUD, not silently absorbed -- the
# queue must never be cited as "HEAD certified".
#
# The head/dirty columns here are sampled at the pre-launch instant and are only a *launch* fact: a
# sibling commit landing in the seconds before python reads the tree makes them disagree with the
# run's own input_fingerprint, which is the authority. Measured 2026-10-03: this script logged cell 4
# as head=4117338 dirty=5 while the run recorded git_rev=2f3da73 git_dirty=False, because the sibling
# committed exactly those five files three seconds before the run folder was created. Read
# parameters.json per cell; treat these two columns as the reason a cell might differ from it.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(dirname "$HERE")"                       # _clock_production
DROCAT="$(dirname "$REPO")"
PY=${PY:-/Users/apple/anaconda3/envs/drocat-4.5.0/bin/python}
OUT=${OUT:-"$DROCAT/local_data/tmvev-grid2x2-$(date +%Y%m%d_%H%M)"}
QUIET_LIMIT=${QUIET_LIMIT:-5400}                # 90 min worst-case wait for a quiet tree
mkdir -p "$OUT"
SUM="$OUT/grid_summary.tsv"
# Two timestamps, not one: `started_at` is when the cell's python was forked, `finished_at` is when it
# returned. An earlier single `started` column was written on completion (line 58 runs after the cell),
# so the queue's own timing record read as if every cell began the instant it ended.
printf 'started_at\tfinished_at\ttarget\tscope\tgit_head\tdirty\texit\tseconds\tlog\n' > "$SUM"

busy() { pgrep -f "python3? -m pytest|RunMappingValidation\.py|verify_tmvev_frozen_gate" >/dev/null 2>&1; }

wait_quiet() {  # cell label; returns 0 once nothing else of ours is running
  local waited=0
  while busy; do
    if [ "$waited" -ge "$QUIET_LIMIT" ]; then
      echo "[20] GAVE UP waiting for a quiet tree after ${waited}s at $(date +%H:%M:%S)" >&2
      return 1
    fi
    [ "$waited" -eq 0 ] && echo "[20] another session is running tests/validation; waiting..."
    sleep 30; waited=$((waited + 30))
  done
  [ "$waited" -gt 0 ] && echo "[20] tree quiet after ${waited}s"
  return 0
}

run_cell() {
  local tgt="$1" scope="$2" tag
  tag="$(echo "${tgt}_${scope}" | tr ':.' '__')"
  if ! wait_quiet; then printf '%s\t%s\t%s\t%s\tABORTED\t-\t1\t-\t-\n' "-" "$(date -Iseconds)" "$tgt" "$scope" >> "$SUM"; return 1; fi
  local head dirty s_iso t0 t1 rc log="$OUT/${tag}.log"
  head=$(git -C "$DROCAT" rev-parse HEAD)
  dirty=$(git -C "$DROCAT" status --porcelain | wc -l | tr -d ' ')
  s_iso=$(date -Iseconds)
  echo "[20] === $tgt / $scope starting $(date +%H:%M:%S) head=${head:0:7} dirty=$dirty"
  echo "[20]     dirty set: $(git -C "$DROCAT" status --porcelain | tr '\n' ';' | cut -c1-200)"
  t0=$(date +%s)
  ( cd "$DROCAT" && "$PY" -u scripts/RunMappingValidation.py \
      --source flywire_FAFB_v783 --target "$tgt" --types circadian_clock \
      --mode family --route-scope "$scope" --output-dir "$OUT" ) > "$log" 2>&1
  rc=$?; t1=$(date +%s)
  echo "[20] === $tgt / $scope exit=$rc in $((t1 - t0))s -> $(basename "$log")"
  [ "$rc" -ne 0 ] && tail -25 "$log"
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$s_iso" "$(date -Iseconds)" "$tgt" "$scope" "${head:0:7}" "$dirty" "$rc" "$((t1 - t0))" "$tag.log" >> "$SUM"
  return "$rc"
}

echo "[20] queue dir $OUT ; grid = 2 targets x 2 route scopes, family mode"
echo "[20] DROCAT head at launch: $(git -C "$DROCAT" rev-parse --short HEAD)"
for scope in curated full; do            # curated first: those are the cells 06 can dock
  for tgt in banc_v888 male-cns:v1.0; do
    run_cell "$tgt" "$scope"
  done
done
HEADS=$(cut -f5 "$SUM" | tail -n +2 | grep -v '^-*$' | sort -u | wc -l | tr -d ' ')
echo "[20] done. distinct git_heads across cells: $HEADS $( [ "$HEADS" = 1 ] && echo '(one tree -- comparable)' || echo '(LOUD: the queue spanned heads -- cite per cell, never as one certified matrix)')"
cat "$SUM"
