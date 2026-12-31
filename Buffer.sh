#!/bin/sh
cd "$(dirname "$0")"
sh start.sh buffer
printf 'Press enter to close.'
read -r answer
