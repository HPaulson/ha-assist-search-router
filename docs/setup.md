# Setup and options

## Requirements

- Home Assistant with an Assist pipeline.
- A Google Gemini API key and a configured Google Gemini conversation agent.
- Optionally, a SearXNG instance reachable from Home Assistant with JSON output
  enabled. Without a URL, the router uses Bing and Google News RSS.

## Install

1. Copy `custom_components/assist_search_router` from this project to
   `/config/custom_components/assist_search_router`.
2. Restart Home Assistant.
3. Configure the Gemini agent as described below.
4. Open **Settings → Devices & services → Add integration** and select
   **Assist Search Router**.

## Configure Gemini

1. Add the [Google Gemini integration](https://www.home-assistant.io/integrations/google_generative_ai_conversation/)
   and enter an API key for the project you intend to use.
2. Configure a conversation agent with all **AI tools** off, including device
   control. Leave **Enable Google Search tool** off. The router supplies search
   results in the question when appropriate.
3. Check the project's billing status in [Google AI Studio](https://aistudio.google.com/).
   Use a project with billing disabled if you need free-tier-only access.
   Check [model pricing](https://ai.google.dev/gemini-api/docs/pricing) and
   [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) for the model
   you select. Requests can fail when free quota runs out.

## Configure the router

Open **Settings → Devices & services → Assist Search Router → Configure** to
change these options after setup.

| Option | Behavior |
| --- | --- |
| Gemini backup conversation agent | Select the Google Gemini agent with device control disabled. Fallback is unavailable without an agent. |
| Search server base URL | Optional HTTP or HTTPS SearXNG base URL, such as `http://searxng:8080`. Do not include credentials, a query or a fragment. Leave blank for Bing and Google News RSS. |
| I confirm billing is disabled for this Gemini project | Required for fallback. This is a confirmation, not a billing check. |
| Monthly Gemini request limit | 0–10,000 reservations per UTC calendar month. The default is 100. Set to 0 to disable fallback. |

### Use SearXNG

Enable JSON in SearXNG's `search.formats` setting. If you already have a
`settings.yml`, add `json` to its existing formats list. For example

```yaml
search:
  formats:
    - html
    - json
```

Restart SearXNG after changing its settings. Enter the base URL, without
`/search`, in the router. The hostname must resolve from the Home Assistant
process. See the [SearXNG search settings](https://docs.searxng.org/admin/settings/settings_search.html).

To check the connection from the Home Assistant network, request

```text
http://searxng:8080/search?q=weather&format=json
```

A successful response contains a `results` array. Use your own host and port.

## Select the conversation agent

Open **Settings → Voice assistants**, edit your assistant, select **Local Voice
Router** as the conversation agent and enable **Prefer handling commands
locally**. Keep your existing speech-to-text and text-to-speech settings.

If you use the third-party Assist Canonicalizer integration, you can select
**Assist Search Router** as its fallback instead. Select **Assist Canonicalizer**
as the pipeline's conversation agent and keep **Prefer handling commands
locally** on. Canonicalizer then has a chance to match requests that native
Assist did not handle.

Try a known device command, a public question and a question about a recent
event. See [Troubleshooting](troubleshooting.md) if a request fails.
