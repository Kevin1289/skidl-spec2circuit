COMPOSE := docker compose
WORKER  := $(COMPOSE) run --rm worker

.PHONY: help build build-data run run-live test validate export dashboard dashboard-dev clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

build: ## Build the worker image (python + ngspice)
	$(COMPOSE) build worker

build-data: build ## Regenerate golden FOMs / manifests / Bode data / schematics via ngspice
	$(WORKER) spec2circuit build

validate: build ## Validate every task.json
	$(WORKER) spec2circuit validate

run: build ## Offline: grade recorded FOMs -> results/results.json
	$(WORKER) spec2circuit run --offline --check

run-live: build ## Live: re-simulate every candidate in ngspice and grade
	$(WORKER) spec2circuit run --live --check

test: build ## Run the test suite
	$(WORKER) pytest

export: build ## Export AI-training data (dataset/)
	$(WORKER) spec2circuit export

dashboard: ## Build the static dashboard from results/results.json
	@mkdir -p dashboard/public && cp results/results.json dashboard/public/results.json
	@mkdir -p dashboard/public/assets && cp -f assets/* dashboard/public/assets/ 2>/dev/null || true
	cd dashboard && npm install && npm run build
	@echo "Static site in dashboard/out/"

dashboard-dev: ## Dashboard in dev mode
	@mkdir -p dashboard/public && cp results/results.json dashboard/public/results.json
	@mkdir -p dashboard/public/assets && cp -f assets/* dashboard/public/assets/ 2>/dev/null || true
	cd dashboard && npm install && npm run dev

clean: ## Remove generated run artifacts
	rm -rf results/run-* dashboard/.next dashboard/out dashboard/public/results.json dashboard/public/assets
