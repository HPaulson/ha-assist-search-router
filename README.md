# Assist Search Router for Home Assistant Assist

Assist Search Router adds web search and quieter voice responses to Home
Assistant Assist. It handles commands locally and sends other requests to
Gemini, with fresh search results when the request calls for them. Gemini’s free
tier is available for eligible projects and models.

## Who it's for

Home Assistant's [Google Gemini integration](https://www.home-assistant.io/integrations/google_generative_ai_conversation/)
already supports Gemini conversations, and Assist can handle commands locally.
However, Google Search grounding isn't available on the Gemini free tier for
newer models such as Gemini 3.5 Flash-Lite, so Gemini can give outdated answers
about current events.

This router searches the web using separate search providers and sends the
results along with your voice request to Gemini. If you don't need live search
or don't mind paying for Google Search grounding, you will not need this
integration. The router is also useful if you want Assist to stay quiet
when it picks up background conversations or music.

## What you can do

- **Look up current information** with SearXNG or public search feeds, then
  pass the results to Gemini.
- **Quiet accidental activations** by filtering obvious background narration
  and asking Gemini to ignore lyrics and speech directed at someone else.
- **Skip routine confirmations** for actions the router handles. Optionally
  map a voice device to a media player for silent pause, resume and next-track
  commands.
- **Silence provider failures** so a temporary Gemini error isn't read aloud.

## How it works

- Assist handles recognized commands locally without calling Gemini.
- For questions that need current information, the router can search with
  SearXNG or Bing and Google News RSS, then send the results to Gemini.
- Other questions can go straight to Gemini.
- Clear background speech can end silently. Gemini can also return no speech
  for an accidental activation. Standalone “stop” and “shut up” end quietly
  when they reach the router.

Detection uses the transcript, so lyrics that sound like real requests can
still get a response. Assist may also speak when its local command handler runs
before the router. The [setup guide](docs/setup.md#quiet-playback-commands)
explains how to route playback commands through the integration.

## Get started

### Install the integration

On recent Home Assistant versions, open **Settings → Marketplace → Add from
link** and enter `https://github.com/HPaulson/ha-assist-search-router`. Choose
**Integration** if asked, install **Assist Search Router**, and restart Home
Assistant when prompted.

On older installations, add the same URL under **HACS → Custom repositories**
as an **Integration**, then download the integration and restart. See the
[Marketplace guide](https://www.home-assistant.io/integrations/marketplace/)
for details.

### Set up Assist

1. Set up [Google Gemini](docs/setup.md#configure-gemini) with device control and
   Google Search disabled.
2. Open **Settings → Devices & services → Add integration**, search for
   **Assist Search Router**, and select the Gemini conversation agent.
3. Confirm billing is disabled for the Google project. Optionally enter a
   SearXNG URL.
4. In **Settings → Voice assistants**, select **Assist Search Router** as the
   conversation agent. Enable **Prefer handling commands locally** for the
   native fast path, or turn it off to let the router silence local actions.

See the [setup guide](docs/setup.md) for search, quiet playback and optional
Assist Canonicalizer settings.

## Examples

| Request | Path |
| --- | --- |
| Turn on the kitchen lights | Home Assistant handles the recognized command locally. |
| When is the next basketball game? | If unmatched locally, the router searches and passes results to Gemini. |
| Write a short birthday message | If unmatched locally, Gemini can answer without a search. |
| Flip a coin | Gemini can answer the instruction without a web search. |
| Background conversation | The router can end without a spoken response. |
| Turn on an unknown device | The router returns the local result for an unrecognized action. |

## Guides

- [Setup and options](docs/setup.md)
- [Routing and privacy](docs/routing-and-privacy.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Contributing](CONTRIBUTING.md)
