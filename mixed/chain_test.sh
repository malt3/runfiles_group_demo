#!/bin/sh
set -eu
actual=$(mixed/root)
printf '%s\n' "$actual"
test "$actual" = 'Hello from the Python root
Go bridge
Hello from the Python leaf (1.0 million)'
