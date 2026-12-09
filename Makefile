# Atajos. Requieren Docker (docker compose).
.PHONY: help build up down logs calendario-estado calendario-actualizar calendario-indice calendario-agrupar calendario-revisar calendario-descargar

help: ## Mostrar comandos disponibles
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-24s\033[0m %s\n", $$1, $$2}'

build: ## Construir la imagen
	docker compose build

up: ## Levantar la API en segundo plano (puerto 8000)
	docker compose up -d api

down: ## Detener la API
	docker compose down

logs: ## Ver logs de la API
	docker compose logs -f api

calendario-estado: ## Ver qué fechas hay cargadas
	docker compose run --rm calendario estado

calendario-actualizar: ## Descargar días nuevos y regenerar ids.json
	docker compose run --rm calendario actualizar

calendario-descargar: ## Descargar un rango: make calendario-descargar DESDE=2027-01-01 HASTA=2027-01-31
	docker compose run --rm calendario descargar $(DESDE) $(HASTA)

calendario-indice: ## Regenerar dist/ids.json
	docker compose run --rm calendario indice

calendario-agrupar: ## Regenerar contemplaciones por ciclo y tiempo litúrgico
	docker compose run --rm calendario agrupar

calendario-revisar: ## Revisar una semana: make calendario-revisar FECHA=2026-12-06
	docker compose run --rm calendario revisar $(FECHA)
