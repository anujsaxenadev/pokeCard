# PokéCard

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Rich](https://img.shields.io/badge/CLI-Rich-4B8BBE?style=flat-square)
![Tests](https://img.shields.io/badge/tests-22%20passing-brightgreen?style=flat-square)

Draw a random Pokémon Trading Card Game card in your terminal.

**Live demo:** https://anujsaxenadev.github.io/pokeCard/

![PokéCard demo](pokeCard.png)

## Run

Needs Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pokecard pikachu
uv run pokecard charizard --open
uv run pokecard "Mr. Mime" --out my-cards
```

Options: `--out DIR` (default `cards`), `--open`, `--version`, `--help`.

The app uses the pokemontcg.io v2 API and retries busy responses.
Set `POKEMONTCG_API_KEY` for higher rate limits.

## Test and typecheck

```bash
uv run pytest
uv run mypy
```
