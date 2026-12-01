#!/bin/bash
cd "$(dirname "$0")" || exit 1
exec ./caduceus-em1ii-newui "$@"
