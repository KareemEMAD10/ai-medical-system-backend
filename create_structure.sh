#!/bin/bash
# This script creates the complete EHR backend structure
# Run: chmod +x create_structure.sh && ./create_structure.sh

echo "Creating EHR Backend Structure..."
mkdir -p app/core app/domain/entities app/domain/enums app/application/services app/application/interfaces
mkdir -p app/infrastructure/database app/infrastructure/models app/infrastructure/repositories
mkdir -p app/infrastructure/ai app/infrastructure/storage app/api/dependencies app/api/v1/endpoints app/api/v1/schemas
mkdir -p migrations data models uploads static tests

echo "Structure created successfully!"
