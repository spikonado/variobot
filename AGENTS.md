# AGENTS.md

## Project Overview

This is a modular robot project called VarioBot.

## Testing

- `prek run -a` covers formatting and linting

### Nix Environments

These provide all dependencies/tools you may need.
Use `./flake.nix` and `./variobot_mcu/flake.nix` through `nix develop -c <command>`.

## Priorities in Order

1. Reliability of code -> Behavior should be predictable under load and during failures
2. Maintainability of code
3. Performance of code

All of these are core priorities; try your best to achieve all of them without having to make tradeoffs.

Reliability comes from fewer moving parts. Add recovery, retries, validation, or idempotency when the task needs them.
