#!/bin/sh
set -eu
actual=$(mixed/deep/shell) || { printf "%s\n" "$actual"; exit 1; }
printf '%s\n' "$actual"
test "$actual" = 'Shell
Python
Go
JavaScript
Rust
C++
Swift
Zig
Kotlin
Java
Hello'
