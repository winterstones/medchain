param(
    [string]$CommandArg
)

$ErrorActionPreference = "Stop"

function Show-Usage {
    Write-Host "MedChain Hybrid Deployment Manager"
    Write-Host "Usage: .\build_scripts.ps1 [command]"
    Write-Host ""
    Write-Host "Commands:"
    Write-Host "  start:local    - (PRESENTATION MODE) Start backend, routing to host bare-metal Ollama."
    Write-Host "  start:docker   - (STANDARD DEV MODE) Start backend and dockerized Ollama."
    Write-Host "  down           - Tear down all containers and networks."
    Write-Host "  build          - Rebuild the docker images."
}

switch ($CommandArg) {
    "start:local" {
        Write-Host "Starting in PRESENTATION MODE (Local Bare-Metal Ollama)..." -ForegroundColor Cyan
        $env:OLLAMA_ENV = "local"
        # Omitting the profile flag ensures ollama is skipped
        docker-compose up -d --build
        Write-Host "MedChain Services running. Routing to -> host.docker.internal:11434" -ForegroundColor Green
    }
    "start:docker" {
        Write-Host "Starting in STANDARD DEV MODE (Dockerized Ollama)..." -ForegroundColor Cyan
        $env:OLLAMA_ENV = "docker"
        # The --profile docker flag activates the ollama service
        docker-compose --profile docker up -d --build
        Write-Host "MedChain Services & Docker Ollama running. Routing to -> http://ollama:11434" -ForegroundColor Green
    }
    "down" {
        Write-Host "Stopping all MedChain services..." -ForegroundColor Yellow
        docker-compose --profile docker down
    }
    "build" {
        Write-Host "Building MedChain backend images..." -ForegroundColor Cyan
        docker-compose build
    }
    default {
        Show-Usage
        exit 1
    }
}
