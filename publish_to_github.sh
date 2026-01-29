#!/bin/bash
# Initialize git, commit, and push to GitHub.
# Run this from the project root. Create a new repo on GitHub first, then:
#   ./publish_to_github.sh
#   # follow the printed steps to add remote and push

set -e
cd "$(dirname "$0")"

if [[ -d .git ]] && git rev-parse --git-dir >/dev/null 2>&1; then
  echo "Git repo already exists."
else
  rm -rf .git 2>/dev/null || true
  git init -b main || { echo "git init failed. Run this script from your project folder on your machine."; exit 1; }
  echo "Initialized git."
fi

git add .
git status

if git diff --cached --quiet 2>/dev/null; then
  echo "Nothing to commit (working tree clean or no tracked files)."
else
  git commit -m "Ward Choir: PDF/audio/isolate tools + GUI"
  echo "Committed."
fi

echo ""
echo "--- Publish to GitHub ---"
echo "1. Create a new repository on GitHub: https://github.com/new"
echo "   (e.g. name: ward-choir, visibility: Public)"
echo "2. Add the remote and push:"
echo ""
echo "   git remote add origin https://github.com/YOUR_USERNAME/ward-choir.git"
echo "   git push -u origin main"
echo ""
echo "   (Use your GitHub username and repo name. Use SSH if you prefer.)"
echo ""
