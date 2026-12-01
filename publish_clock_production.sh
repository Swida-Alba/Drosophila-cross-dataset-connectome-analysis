#!/usr/bin/env bash
# Re-publish the code-only `clock-production` branch to DROCAT's GitHub repo.
#
# This checkout keeps the full material (data, figures, archive, workspaces,
# article-level). The published branch carries only the generation code, run
# records and rules. History is rewritten deterministically from HEAD by
# git-filter-repo, so each publish force-pushes a leaf branch that must never
# be merged into v4.5.0 (AGENTS.md §6, README.md "Git model").
#
# Needs git-filter-repo on PATH and push credentials for the DROCAT remote.
# Usage: ./publish_clock_production.sh
# Env:   REMOTE=<git url>  override the DROCAT remote
#        BRANCH=<name>     override the branch name
set -euo pipefail

PROJECT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REMOTE="${REMOTE:-https://github.com/Swida-Alba/Drosophila-cross-dataset-connectome-analysis.git}"
BRANCH="${BRANCH:-clock-production}"

command -v git-filter-repo >/dev/null || { echo "git-filter-repo not on PATH" >&2; exit 1; }

TMP="$(mktemp -d "${TMPDIR:-/tmp}/clock-production-publish.XXXXXX")"
MIRROR="$TMP/repo.git"
trap 'rm -rf "$TMP"' EXIT

git clone --quiet --mirror "$PROJECT" "$MIRROR"
cd "$MIRROR"

# Keep-set: update together with README.md's "Git model" list.
git filter-repo --force \
    --path analysis/ \
    --path records/ \
    --path docs/ \
    --path README.md \
    --path AGENTS.md \
    --path ARTIFACT_INDEX.md \
    --path drocat_backend.py \
    --path .gitignore \
    --path .gitattributes \
    --path publish_clock_production.sh

# This machine reaches GitHub directly through the VPN tunnel while the
# machine-wide http.proxy setting can point at a stopped local proxy; the
# empty overrides ignore it. Drop them on networks that need a proxy.
GIT_TERMINAL_PROMPT=0 git -c http.proxy= -c https.proxy= push --force "$REMOTE" \
    "refs/heads/$BRANCH:refs/heads/$BRANCH"

echo "published $(git rev-parse "refs/heads/$BRANCH") -> $REMOTE ($BRANCH)"
