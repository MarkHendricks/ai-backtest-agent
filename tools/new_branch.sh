#!/bin/bash
# tools/new_branch.sh
# Creates a unique researcher/<date>[-N] branch and checks it out.
# Never overwrites or reuses an existing branch.
#
# Usage: ./tools/new_branch.sh
# Prints: BRANCH: <branch-name>
 
set -e
 
base="researcher/$(date +%b%d | tr A-Z a-z)"
branch="$base"
n=1
 
# Check both local and remote refs to avoid collisions
while git show-ref --verify --quiet "refs/heads/$branch" \
   || git show-ref --verify --quiet "refs/remotes/origin/$branch"; do
  n=$((n+1))
  branch="${base}-${n}"
done
 
git checkout -b "$branch"
echo "BRANCH: $branch"
