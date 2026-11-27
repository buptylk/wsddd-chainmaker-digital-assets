#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/contract"
export CGO_ENABLED=0 GOOS=linux GOARCH=amd64
printf 'TEAM=wsddd official CMNFA source build\n'
date -Is
go build -trimpath -ldflags='-s -w' -o wsddd_cmnfa .
7z a -t7z wsddd_cmnfa.7z wsddd_cmnfa
sha256sum nfa.go access_control.go go.mod wsddd_cmnfa.7z
date -Is
