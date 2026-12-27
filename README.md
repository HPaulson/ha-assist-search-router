# Assist Search Router for Home Assistant Assist

Assist Search Router adds Gemini and web search to Home Assistant's Assist
for non-command requests. Gemini’s free tier is available for eligible
projects and models.

## Who it's for

Home Assistant's [Google Gemini integration](https://www.home-assistant.io/integrations/google_generative_ai_conversation/)
already supports Gemini conversations, and Assist can handle commands locally.
However, Google Search grounding isn't available on the Gemini free tier for
newer models such as Gemini 3.5 Flash-Lite, so Gemini can give outdated answers
about current events.

This router searches the web using separate search providers and sends the
results along with your voice request to Gemini. If you don't need live search
or don't mind paying for Google Search grounding, you will not need this
integration.

## How it works

- Assist handles recognized commands locally without calling Gemini.
- For questions that need current information, the router can search with
  SearXNG or Bing and Google News RSS, then send the results to Gemini.
- Other questions can go straight to Gemini.
- The router counts Gemini requests against a monthly limit of 100 by default.
  Failed requests count too.

The router suppresses spoken acknowledgments for routine actions it handles.
Assist may still speak when it handles a command before the router runs.

## Get started

### Install with HACS

1. Open **HACS → ⋮ → Custom repositories**.
2. Enter this repository's GitHub URL, select **Integration**, and click **Add**.
3. Find **Assist Search Router** in HACS and download it.
4. Restart Home Assistant.

### Set up Assist

1. Set up [Google Gemini](docs/setup.md#configure-gemini) with device control and
   Google Search disabled.
2. Open **Settings → Devices & services → Add integration**, search for
   **Assist Search Router**, and select the Gemini conversation agent.
3. Confirm the Google project's billing status and set the monthly request
   limit. Optionally enter a SearXNG URL.
4. In **Settings → Voice assistants**, select **Assist Search Router** as the
   conversation agent and enable **Prefer handling commands locally**.

See the [setup guide](docs/setup.md) for search configuration and an optional
Assist Canonicalizer setup.

## Examples

| Request | Path |
| --- | --- |
| Turn on the kitchen lights | Home Assistant handles the recognized command locally. |
| When is the next basketball game? | If unmatched locally, the router searches and passes results to Gemini. |
| Write a short birthday message | If unmatched locally, Gemini can answer without a search. |
| Turn on an unknown device | The router returns the local result for an unrecognized action. |

## Guides

- [Setup and options](docs/setup.md)
- [Routing and privacy](docs/routing-and-privacy.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Contributing](CONTRIBUTING.md)
