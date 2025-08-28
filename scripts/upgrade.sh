#!/bin/bash
cd /bot

# Drop containers
docker compose down

git switch Telegram-Bot-stable
git reset --hard HEAD
git pull
