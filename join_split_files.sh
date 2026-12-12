#!/bin/sh
# Склеивает файлы, разбитые на *.partNN из-за лимита GitHub 100 МБ.
# Запуск из корня репозитория: ./join_split_files.sh
set -e
find . -name '*.part00' | while read -r p; do
  base=$(printf '%s' "$p" | sed 's/\.part00$//')
  echo "join: $base"
  cat "$base".part?? > "$base.tmp" && mv "$base.tmp" "$base"
  rm -f "$base".part??
done
echo "done"
