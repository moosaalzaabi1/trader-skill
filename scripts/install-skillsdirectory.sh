#!/usr/bin/env bash
set -euo pipefail

# Download, extract, and review the skillsdirectory manager package
# before executing it. Only run npx after you have reviewed the package.

curl -LO https://www.skillsdirectory.com/manager/skillsdirectory.tgz

mkdir -p skillsdirectory && tar -xzf skillsdirectory.tgz -C skillsdirectory

# review package.json, scripts, and any postinstall hooks
echo "Review skillsdirectory/package.json, scripts, and any postinstall hooks before continuing."

read -r -p "Proceed with install? Type 'yes' to continue: " answer
if [ "$answer" != "yes" ]; then
  echo "Aborted by user."
  exit 1
fi

npx -y ./skillsdirectory  # only after review
