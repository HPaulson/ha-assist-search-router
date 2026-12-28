# Changelog

## Unreleased

- Filter obvious background narration and ask Gemini to ignore lyrics and
  overheard speech while accepting instructions without question wording.
- End silently on Gemini errors, timeouts and silence responses. Standalone
  stop and shut-up requests also end quietly.
- Add optional device-scoped playback controls for silent pause, resume and
  next-track commands.
- Search for explicit lookups and current information, with bounded waits for
  search and Gemini.

## 1.1.0

- Remove the monthly Gemini request limit and counter.

## v1

- Local-first Assist routing with optional Gemini fallback.
- Search through SearXNG or public feeds, with bounded page excerpts.
- Persistent monthly Gemini request limits.
