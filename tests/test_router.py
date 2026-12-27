"""Tests for local-first routing and the persistent request guard."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from homeassistant.components import conversation as ha_conversation
from homeassistant.helpers import intent

from custom_components.assist_search_router import conversation as router
from custom_components.assist_search_router.const import (
    CONF_FREE_PROJECT,
    CONF_GEMINI_AGENT,
    CONF_MONTHLY_LIMIT,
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
    assert router.needs_search("Explain plate tectonics")


async def test_guard_serializes_and_persists(monkeypatch):
    store = MagicMock()
    state = {}

    async def load():
        return state.copy()

    async def save(data):
        await asyncio.sleep(0)
        state.update(data)

    store.async_load = load
    store.async_save = save
    monkeypatch.setattr(router, "Store", lambda *args: store)
    guard = router.MonthlyGuard(None, "entry")
    assert sum(await asyncio.gather(*(guard.reserve(3) for _ in range(10)))) == 3
    assert state["count"] == 3
    assert not await guard.reserve(0)
    state.update(month="2000-01", count=300)
    assert await guard.reserve(3)
    assert state["count"] == 1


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
        options={CONF_GEMINI_AGENT: "conversation.gemini", CONF_MONTHLY_LIMIT: 5},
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


async def test_search_routes_with_evidence_and_reservation(monkeypatch):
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
            CONF_MONTHLY_LIMIT: 2,
        },
    )
    entity = router.AssistSearchRouter(MagicMock(), entry)
    entity.hass = MagicMock()
    entity.guard.reserve = AsyncMock(return_value=True)
    user = SimpleNamespace(
        text="When do the Eagles play?",
        context=MagicMock(),
        language="en",
        device_id=None,
        satellite_id=None,
        conversation_id="session",
    )
    assert await entity.async_process(user) is cloud
    entity.guard.reserve.assert_awaited_once_with(2)
    search.assert_awaited_once()
    assert converse.await_args.kwargs["agent_id"] == "conversation.gemini"
    assert "Friday" in converse.await_args.args[1]
    assert converse.await_args.args[2] == "session"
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


def test_counter_uses_router_storage(monkeypatch):
    store = MagicMock()
    monkeypatch.setattr(router, "Store", store)
    entry = SimpleNamespace(entry_id="new", data={}, options={})
    router.AssistSearchRouter(MagicMock(), entry)
    assert store.call_args.args[2] == "assist_search_router.router.new"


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
