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

The router asks Gemini to return a special silence marker for clearly
unintelligible speech or accidental activation. The router removes the marker
and returns empty speech, so Assist can skip text to speech. Standalone stop
and shut up requests also return without speech when they reach the router.
Recognized commands such as stopping music still run locally.

Gemini uses a separate chat session so its streamed text cannot reach the
satellite before the router checks the reply. Follow-up requests keep the same
Gemini session while the Assist conversation is active. Classification is
best effort and still requires a Gemini request for ambiguous speech.

For English, the router skips clear background narration before calling Gemini.
Other transcripts go to Gemini for classification, including instructions and
short requests without question marks. The model is instructed to ignore
overheard conversation and singing unless there is a request for the assistant.
Transcription alone cannot reliably distinguish lyrics or conversation from a
spoken question, so some false activations and missed requests remain possible.

Gemini errors, including errors returned as spoken text by the HA integration,
and timeouts end silently. Search runs for explicit lookups and requests that
appear to need current information. Search has a six-second budget and Gemini
has a 15-second budget. A search timeout still allows a question to reach Gemini.

An optional playback source device and target media player let the router handle
standalone pause, resume, and next-track commands without spoken confirmation.
Disable **Prefer handling commands locally** for the pipeline when the router
must receive those commands. The router still tries HA's local agent first for
other commands. Playback is limited to the configured source device and its
children. Wake confidence is not part of the conversation input, so it is not
used for filtering.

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
