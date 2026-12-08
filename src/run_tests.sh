#!/bin/bash
# run tests for all apps

APPS="main utils events multimedia biblioref leisref institution oer title thesaurus suggest classification error_reporting reports api"

for app in $APPS
do
    echo "Running tests from [$app]"
    uv run python -W ignore manage.py test -v 1 $app
done

