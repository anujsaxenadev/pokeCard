# PokéCard

Draw a random Pokémon Trading Card Game card in your terminal.

![PokéCard demo](pokeCard.png)

**Live demo:** https://anujsaxenadev.github.io/pokeCard/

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

## Project layout

- `pokecard/domain` — card models, errors, ports and `CardDrawService`
- `pokecard/infrastructure` — pokemontcg.io client, image downloader, system opener
- `pokecard/presentation` — command line interface and Rich renderer
- `docs/` — static web demo (GitHub Pages)
