.PHONY: build

contractName ?= "nfa"
targetARCH ?= amd64
crypto := ""

ifeq ($(shell uname),Linux)
  crypto=-tags crypto
endif

build:
	@echo "[CMD] make build contractName=$(contractName) targetARCH=$(targetARCH)"
	@GOOS=linux GOARCH=$(targetARCH) go build -ldflags="-s -w" -o $(contractName) $(crypto)
	@echo "[OK] Compiled project to contract bin $(contractName)."
	@7z a $(contractName) $(contractName) -sdel > /dev/null
	@echo "[OK] Compressed contract bin to $(contractName).7z."
	@echo "[OK] Completed!"
	@echo -e "[NOTE] The default ARCH is amd64, it needs to be the same with the vm-engine host machine's ARCH.\nYou can execute \"go tool dist list -json\" to get all ARCHs from GOARCH."
