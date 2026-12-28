# Troubleshooting

## The router does not appear

Check that `/config/custom_components/assist_search_router/manifest.json` exists.
Restart Home Assistant after copying the integration, then search for
**Assist Search Router** under **Add integration**. Check the Home Assistant log
for setup errors.

## Gemini never answers

- Select the router in the assistant's conversation agent setting, or set it
  as the fallback in Assist Canonicalizer.
- Check the router's options. A Gemini agent and billing confirmation are
  required.
- Check that the selected Google Gemini agent has no device-control tools.
- Check the Home Assistant log and Google AI Studio for quota or API errors.

## Current answers are out of date

Check that the search provider returns results from the Home Assistant network.
For SearXNG, request `/search?q=weather&format=json` and check the JSON
`results` field. A missing JSON format can produce an HTTP 403 response.

Search may return stale pages or no results. Try the query in the search
provider directly. Google Gemini's own Search tool should remain disabled
for this setup.

## A device command fails

Check **Settings → Voice assistants → Expose** and confirm the entity is
exposed to Assist. Test the command in the Assist text interface. Check the
entity name and area if the spoken name was transcribed differently.

The router does not ask Gemini to perform device actions. A command that HA
cannot match can still fail even when the entity is exposed.

## Commands still speak

The router silences a set of successful actions it handles. Commands handled
by the pipeline's local fast path bypass the router. Check which agent handled
the request in the Assist debug view. Errors and state queries retain their
responses.

To let the router silence successful routine actions, select it as the
conversation agent and turn off **Prefer handling commands locally**. The
router still tries HA locally. See [Quiet playback commands](setup.md#quiet-playback-commands)
for device-specific playback.

## Background speech gets an answer

Check the transcript in the Assist debug view. The router filters obvious
background narration and asks Gemini to ignore lyrics and overheard speech.
Some transcripts sound like real requests, so filtering can miss them. If
the transcript is wrong, check the voice device's microphone and wake word
settings.

## A request ends without a reply

Try the full request in the Assist text interface. Short fragments can be
mistaken for background speech. Gemini errors and timeouts also end silently.
Check the Home Assistant log for errors.
