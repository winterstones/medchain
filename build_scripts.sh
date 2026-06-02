#!/bin/bash

# Exit immediately if a command exits with a non-zero status.
set -e

COMMAND=$1

function print_usage() {
    echo "MedChain Hybrid Deployment Manager"
    echo "Usage: ./build_scripts.sh [command]"
    echo ""
    echo "Commands:"
    echo "  start:local    - (PRESENTATION MODE) Start backend, routing to host bare-metal Ollama."
    echo "  start:docker   - (STANDARD DEV MODE) Start backend and dockerized Ollama."
    echo "  down           - Tear down all containers and networks."
    echo "  build          - Rebuild the docker images."
}

case $COMMAND in
    start:local)
        echo "🚀 Starting in PRESENTATION MODE (Local Bare-Metal Ollama)..."
        export OLLAMA_ENV=local
        # Omitting the profile flag ensures ollama is skipped
        docker-compose up -d --build
        echo "✅ MedChain Services running. Routing to -> host.docker.internal:11434"
        ;;
        
    start:docker)
        echo "🐳 Starting in STANDARD DEV MODE (Dockerized Ollama)..."
        export OLLAMA_ENV=docker
        # The --profile docker flag activates the ollama service
        docker-compose --profile docker up -d --build
        echo "✅ MedChain Services & Docker Ollama running. Routing to -> http://ollama:11434"
        ;;
        
    down)
        echo "🛑 Stopping all MedChain services..."
        docker-compose --profile docker down
        ;;
        
    build)
        echo "📦 Building MedChain backend images..."
        docker-compose build
        ;;
        
    *)
        print_usage
        exit 1
        ;;
esac
