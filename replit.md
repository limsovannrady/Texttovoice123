# Text-to-Voice Telegram Bot

## Overview

A Telegram bot that converts any text message into a voice message using Google Text-to-Speech (gTTS).

## Stack

- **Language**: Python 3.11+
- **Package manager**: uv
- **Bot library**: python-telegram-bot >= 22.7
- **TTS library**: gTTS (Google Text-to-Speech)

## Features

- Send any text message → bot replies with a voice note
- `/start` — welcome message with instructions
- `/lang <code>` — set TTS language per user (default: `en`)
  - Supported codes: `en`, `km`, `fr`, `es`, `zh-cn`, and many more

## Setup

Set the `TELEGRAM_BOT_TOKEN` environment variable with your bot token from @BotFather.

## Files

- `bot.py` — main bot logic
- `pyproject.toml` — project dependencies
- `uv.lock` — lockfile
