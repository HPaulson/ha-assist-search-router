# Troubleshooting

## The router does not appear

Check that `/config/custom_components/assist_search_router/manifest.json` exists.
Restart Home Assistant after copying the integration, then search for
**Assist Search Router** under **Add integration**. Check the Home Assistant log
for setup errors.

## Gemini never answers

- Select the router in the assistant's conversation agent setting, or set it
  as the fallback in Assist Canonicalizer.
- Check the router's options. A Gemini agent, billing confirmation and a
  nonzero monthly limit are required.
- Check that the selected Google Gemini agent has no device-control tools.
- Check the Home Assistant log and Google AI Studio for quota or API errors.
  Failed cloud calls count against the monthly limit.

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
