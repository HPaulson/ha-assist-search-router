# Setup and options

## Requirements

- Home Assistant with an Assist pipeline.
- A Google Gemini API key and a configured Google Gemini conversation agent.
- Optionally, a SearXNG instance reachable from Home Assistant with JSON output
  enabled. Without a URL, the router uses Bing and Google News RSS.

## Install

On recent Home Assistant versions, open **Settings → Marketplace → Add from
link** and enter `https://github.com/HPaulson/ha-assist-search-router`. Choose
**Integration** if asked, install **Assist Search Router**, and restart Home
Assistant when prompted.

For older installations, add the repository under **HACS → Custom repositories**
as an **Integration**, download it and restart. Then open **Settings → Devices
& services → Add integration** and select **Assist Search Router**.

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
| Playback command source device (optional) | Voice device whose standalone playback commands the router should handle. |
| Playback target player (optional) | Media player to control for that device. Select both playback options or leave both blank. |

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

Open **Settings → Voice assistants**, edit your assistant, select **Assist Search
Router** as the conversation agent. Keep your existing speech-to-text and
text-to-speech settings.

Enable **Prefer handling commands locally** for the native fast path. Turn it
off if you want the router to suppress spoken confirmations for routine
actions. The router still tries Home Assistant locally before using Gemini.

If you use the third-party Assist Canonicalizer integration, you can select
**Assist Search Router** as its fallback instead. Select **Assist Canonicalizer**
as the pipeline's conversation agent and keep **Prefer handling commands
locally** on. Canonicalizer then has a chance to match requests that native
Assist did not handle.

## Quiet playback commands

To silence standalone pause, resume and next-track commands from a particular
voice device, select both the source device and its target player in the
router's options. The pipeline must use the router and have **Prefer handling
commands locally** turned off. Test from the voice device itself, since text
requests do not identify a source device.

Try a known device command, a public question and a question about a recent
event. See [Troubleshooting](troubleshooting.md) if a request fails.
