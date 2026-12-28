"""Tests for local-first routing and Gemini fallback."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.components import conversation as ha_conversation
from homeassistant.helpers import intent

from custom_components.assist_search_router import conversation as router
from custom_components.assist_search_router.const import (
    CONF_FREE_PROJECT,
    CONF_GEMINI_AGENT,
)


def result(code=None):
    response = intent.IntentResponse(language="en")
    if code is not None:
        response.async_set_error(code, "Local error")
    else:
        response.async_set_speech("")
    return ha_conversation.ConversationResult(response=response)


def test_only_no_match_falls_back():
    assert router.is_unmatched(result(intent.IntentResponseErrorCode.NO_INTENT_MATCH))
    assert not router.is_unmatched(result(intent.IntentResponseErrorCode.NO_VALID_TARGETS))
    assert not router.is_unmatched(result(intent.IntentResponseErrorCode.FAILED_TO_HANDLE))
    assert not router.is_unmatched(result())


def test_public_questions_recover_from_invalid_targets():
    invalid = result(intent.IntentResponseErrorCode.NO_VALID_TARGETS)
    assert router.is_unmatched(invalid, "What is the capital of Mexico?")
    assert router.is_unmatched(invalid, "When does the lunar eclipse occur?")
    assert not router.is_unmatched(invalid, "Turn on the kitchen light")
    assert not router.is_unmatched(invalid, "Is the garage door open?")
    assert not router.is_unmatched(invalid, "What is my address?")
    assert not router.is_unmatched(
        result(intent.IntentResponseErrorCode.FAILED_TO_HANDLE), "What is ice?"
    )


def test_search_detection():
    assert router.needs_search("When do the Eagles play?")
    assert router.needs_search("Search for the latest weather")
    assert not router.needs_search("Write a short story")
    assert not router.needs_search("Turn off the lights")
    assert not router.needs_search("What is my address?")
    assert not router.needs_search("Can you unlock the front door?")
    assert router.needs_search("Upcoming meteor showers in January")
    assert not router.needs_search("Explain plate tectonics")


async def test_local_actions_never_call_cloud(monkeypatch):
    local = result()
    converse = AsyncMock(return_value=local)
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    entity = router.AssistSearchRouter(
        MagicMock(), SimpleNamespace(entry_id="entry", data={}, options={})
    )
    entity.hass = MagicMock()
    user = SimpleNamespace(
        text="Pause",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id=None,
    )
    assert await entity.async_process(user) is local
    assert converse.await_count == 1


async def test_cloud_requires_free_opt_in(monkeypatch):
    local = result(intent.IntentResponseErrorCode.NO_INTENT_MATCH)
    converse = AsyncMock(return_value=local)
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    entry = SimpleNamespace(
        entry_id="entry",
        data={},
        options={CONF_GEMINI_AGENT: "conversation.gemini"},
    )
    entity = router.AssistSearchRouter(MagicMock(), entry)
    entity.hass = MagicMock()
    user = SimpleNamespace(
        text="When is the game?",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id=None,
    )
    assert await entity.async_process(user) is local
    assert converse.await_count == 1
    entry.options[CONF_FREE_PROJECT] = False
    assert await entity.async_process(user) is local
    assert converse.await_count == 2


async def test_search_routes_with_evidence(monkeypatch):
    local = result(intent.IntentResponseErrorCode.NO_INTENT_MATCH)
    cloud = result()
    converse = AsyncMock(side_effect=[local, cloud])
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    monkeypatch.setattr(
        router.conversation,
        "async_get_agent",
        lambda *_: MagicMock(spec=ha_conversation.ConversationEntity, supported_features=0),
    )
    monkeypatch.setattr(
        router.er,
        "async_get",
        lambda *_: MagicMock(
            async_get=MagicMock(
                return_value=SimpleNamespace(
                    domain="conversation", platform="google_generative_ai_conversation"
                )
            )
        ),
    )
    search = AsyncMock(return_value='{"title":"Schedule","content":"Friday"}')
    monkeypatch.setattr(router.web_evidence, "enriched_context", search)
    entry = SimpleNamespace(
        entry_id="entry",
        data={},
        options={
            CONF_FREE_PROJECT: True,
            CONF_GEMINI_AGENT: "conversation.gemini",
            "monthly_limit": 0,  # Legacy options no longer block fallback.
        },
    )
    entity = router.AssistSearchRouter(MagicMock(), entry)
    entity.hass = MagicMock()
    user = SimpleNamespace(
        text="When do the Eagles play?",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id="session",
    )
    assert await entity.async_process(user) is cloud
    search.assert_awaited_once()
    assert converse.await_args.kwargs["agent_id"] == "conversation.gemini"
    assert "Friday" in converse.await_args.args[1]
    assert converse.await_args.args[2] == "assist_search_router:session"
    assert cloud.conversation_id == "session"


async def test_router_is_registered_in_assist(hass):
    from homeassistant.helpers import entity_registry as er
    from homeassistant.setup import async_setup_component
    from pytest_homeassistant.common import MockConfigEntry

    assert await async_setup_component(hass, "homeassistant", {})
    entry = MockConfigEntry(domain="assist_search_router", options={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entities = er.async_get(hass)
    entity_id = entities.async_get_entity_id(
        "conversation", "assist_search_router", f"{entry.entry_id}_router"
    )
    assert entity_id is not None
    assert hass.states.get(entity_id) is not None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_only_successful_routine_actions_are_silent(monkeypatch):
    action = result()
    action.response.response_type = intent.IntentResponseType.ACTION_DONE
    action.response.intent = SimpleNamespace(intent_type="HassMediaPause")
    action.response.async_set_speech("Paused")
    converse = AsyncMock(return_value=action)
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    entity = router.AssistSearchRouter(
        MagicMock(), SimpleNamespace(entry_id="entry", data={}, options={})
    )
    entity.hass = MagicMock()
    user = SimpleNamespace(
        text="Pause",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id=None,
    )
    assert await entity.async_process(user) is action
    assert action.response.speech["plain"]["speech"] == ""


async def test_unmatched_action_does_not_call_gemini(monkeypatch):
    local = result(intent.IntentResponseErrorCode.NO_INTENT_MATCH)
    converse = AsyncMock(return_value=local)
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    entry = SimpleNamespace(
        entry_id="entry",
        data={},
        options={CONF_FREE_PROJECT: True, CONF_GEMINI_AGENT: "conversation.gemini"},
    )
    entity = router.AssistSearchRouter(MagicMock(), entry)
    entity.hass = MagicMock()
    user = SimpleNamespace(
        text="Turn on the bedroom humidify",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id=None,
    )
    assert await entity.async_process(user) is local
    assert converse.await_count == 1


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("I see. And each color is like a different type of oil, you know? Yeah.", False),
        ("Like that's not fair.", False),
        ("Childhood.", True),
        ("When do the Eagles play?", True),
        ("Could you explain plate tectonics?", True),
        ("Explain plate tectonics", True),
        ("Eagles next game", True),
        ("And tomorrow?", True),
    ],
)
def test_request_detection(text, expected):
    assert router.looks_like_request(text) is expected


def cloud_router(monkeypatch, cloud_result):
    local = result(intent.IntentResponseErrorCode.NO_INTENT_MATCH)
    converse = AsyncMock(side_effect=[local, cloud_result])
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    monkeypatch.setattr(
        router.conversation,
        "async_get_agent",
        lambda *_: MagicMock(spec=ha_conversation.ConversationEntity, supported_features=0),
    )
    monkeypatch.setattr(
        router.er,
        "async_get",
        lambda *_: MagicMock(
            async_get=MagicMock(
                return_value=SimpleNamespace(
                    domain="conversation", platform="google_generative_ai_conversation"
                )
            )
        ),
    )
    monkeypatch.setattr(router.web_evidence, "enriched_context", AsyncMock(return_value="[]"))
    entry = SimpleNamespace(
        entry_id="entry",
        data={},
        options={CONF_FREE_PROJECT: True, CONF_GEMINI_AGENT: "conversation.gemini"},
    )
    entity = router.AssistSearchRouter(MagicMock(), entry)
    entity.hass = MagicMock()
    user = SimpleNamespace(
        text="What is the capital of Mexico?",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id=None,
    )
    return entity, user, converse


async def test_provider_error_speech_is_suppressed(monkeypatch):
    cloud = result()
    cloud.response.async_set_speech(
        "Sorry, I had a problem getting a response from Google Generative AI.: 503"
    )
    entity, user, _ = cloud_router(monkeypatch, cloud)
    answer = await entity.async_process(user)
    assert answer.response.speech["plain"]["speech"] == ""


async def test_provider_exception_is_suppressed(monkeypatch):
    entity, user, converse = cloud_router(monkeypatch, None)
    converse.side_effect = [result(intent.IntentResponseErrorCode.NO_INTENT_MATCH), TimeoutError()]
    answer = await entity.async_process(user)
    assert answer.response.speech["plain"]["speech"] == ""


async def test_background_conversation_never_calls_cloud(monkeypatch):
    entity, user, converse = cloud_router(monkeypatch, result())
    user.text = "I see. And each color is like a different type of oil, you know? Yeah."
    answer = await entity.async_process(user)
    assert answer.response.speech["plain"]["speech"] == ""
    assert converse.await_count == 1


@pytest.mark.parametrize(
    ("text", "service"),
    [
        ("Pause music.", "media_pause"),
        ("Resume playback", "media_play"),
        ("Skip this song", "media_next_track"),
        ("Play jazz", None),
    ],
)
def test_playback_commands(text, service):
    assert router.playback_service(text) == service


async def test_playback_runs_only_for_configured_source(monkeypatch):
    from custom_components.assist_search_router.const import (
        CONF_PLAYBACK_DEVICE,
        CONF_PLAYBACK_PLAYER,
    )

    entry = SimpleNamespace(
        entry_id="entry",
        data={},
        options={
            CONF_PLAYBACK_DEVICE: "show",
            CONF_PLAYBACK_PLAYER: "media_player.show",
        },
    )
    entity = router.AssistSearchRouter(MagicMock(), entry)
    entity.hass = MagicMock()
    entity.hass.services.async_call = AsyncMock()
    monkeypatch.setattr(
        router.dr,
        "async_get",
        lambda _: MagicMock(
            async_get=MagicMock(return_value=SimpleNamespace(via_device_id="show"))
        ),
    )
    converse = AsyncMock(return_value=result())
    monkeypatch.setattr(router.conversation, "async_converse", converse)
    user = SimpleNamespace(
        text="Pause",
        context=MagicMock(),
        language="en",
        device_id="satellite",
        satellite_id=None,
        conversation_id=None,
    )
    answer = await entity.async_process(user)
    assert answer.response.speech["plain"]["speech"] == ""
    entity.hass.services.async_call.assert_awaited_once_with(
        "media_player",
        "media_pause",
        {"entity_id": "media_player.show"},
        blocking=True,
        context=user.context,
    )
    converse.assert_not_awaited()
    user.device_id = "show"
    assert router.playback_source_matches(entity.hass, user, "show")
    user.device_id = None
    assert not router.playback_source_matches(entity.hass, user, "show")


def test_non_question_requests_are_not_rejected():
    assert router.looks_like_request("Flip a coin")
    assert router.looks_like_request("Give me a random number")
    assert router.looks_like_request("I need a recipe for soup")
    assert not router.needs_search("Flip a coin")
