#!/bin/sh
set -eu

cp -a /workspace/src/. /workspace/generated/

cd /workspace/generated

git init --initial-branch=master
git config user.email admin@catgallery.local
git config user.name 'Cat Gallery Admin'
git add -A
git commit -m 'Initial commit: Cat Gallery; Moving changes from development to master'

git checkout -b development
printf '%s\n' 'FLAG{g17_upl04d3d_1n_pl41n_516h7}' > flag.txt
git add flag.txt
git commit -m 'Store flag'

git checkout master
rm -f flag.txt
