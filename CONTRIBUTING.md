# Contributing

Reports from a real Miyoo Mini Plus are the most useful contribution: say which theme, which system version, and what you saw or heard. A photo helps.

For changes:

1. `pip install -r requirements.txt`, and install `ffmpeg`.
2. Make the change, then run `python3 build.py` and `python3 -m pytest -n 4`.
3. If a screen changed, run `tools/preview.sh` for each theme into `docs/images/<edition>`, then `python3 tools/media.py`, and look at every screen.

Only send work you made or may license: code under MIT, art and sound under CC BY 4.0. No film stills, logos, actors' likenesses or soundtrack recordings.
