# Routing and privacy

## Request path

1. With **Prefer handling commands locally** enabled, Home Assistant tries its
   built-in intent handler before calling the selected conversation agent.
2. If selected, Assist Canonicalizer can try a local match before forwarding
   to the router.
3. The router tries Home Assistant's conversation agent. It returns successful
   local results and most local errors. It may treat a missing target as a
   public question when the text looks like a question and does not look like
   a device request.
4. For eligible fallback requests, the router checks its configuration,
   searches when the text appears to need public information, then calls Gemini.

The router suppresses speech for a set of successful routine actions it handles
itself. A command completed by the pipeline's native fast path never reaches
that code. Spoken feedback depends on the pipeline and satellite.

Action and privacy checks use text patterns. They can miss a phrase or
classify it incorrectly. The router does not grant Gemini device control.

## Search

With a SearXNG URL, the router requests JSON from `/search` and uses up to
five results. Without a URL, it queries Bing and Google News RSS and ranks the
returned items. Providers may block requests or return incomplete or stale
results.

The router can fetch excerpts from up to three public HTTPS result pages
concurrently. Page fetches share a two-second budget. Completed excerpts are
kept when slower requests are cancelled. Search and page retrieval can fail
independently. Gemini receives the available evidence and is asked to say when
it does not establish the answer.

## Data sent outside Home Assistant

| Recipient | Data |
| --- | --- |
| Search provider | The search query. A SearXNG instance may forward it to upstream engines. |
| Public result sites | HTTPS requests for selected result URLs. |
| Google Gemini | The fallback question, system instructions, any conversation history supplied by HA, and any search results or excerpts included with the question. |

Requests matching the router's personal-word or action patterns skip search,
but eligible requests can still go to Gemini. Avoid sensitive input when cloud
fallback is enabled. Review the privacy policies of your search engines and
Google. See [Google's Gemini terms](https://ai.google.dev/gemini-api/terms).
