"""Configure Assist Search Router."""

from urllib.parse import urlsplit

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig, TextSelector

from .const import (
    CONF_FREE_PROJECT,
    CONF_GEMINI_AGENT,
    CONF_MONTHLY_LIMIT,
    CONF_SEARCH_URL,
    DOMAIN,
)


def valid_url(value):
    if not value:
        return True
    if any(char.isspace() for char in value):
        return False
    try:
        p = urlsplit(value)
        return bool(
            p.scheme in ("http", "https")
            and p.hostname
            and p.username is None
            and p.password is None
            and not p.query
            and not p.fragment
            and (p.port is None or 0 < p.port < 65536)
        )
    except ValueError:
        return False


def schema(v):
    return vol.Schema(
        {
            vol.Optional(
                CONF_GEMINI_AGENT, description={"suggested_value": v.get(CONF_GEMINI_AGENT)}
            ): EntitySelector(
                EntitySelectorConfig(
                    domain="conversation", integration="google_generative_ai_conversation"
                )
            ),
            vol.Optional(
                CONF_SEARCH_URL, description={"suggested_value": v.get(CONF_SEARCH_URL)}
            ): TextSelector(),
            vol.Required(CONF_FREE_PROJECT, default=v.get(CONF_FREE_PROJECT, False)): bool,
            vol.Required(CONF_MONTHLY_LIMIT, default=v.get(CONF_MONTHLY_LIMIT, 100)): vol.All(
                vol.Coerce(int), vol.Range(min=0, max=10000)
            ),
        }
    )


class RouterFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        defaults = {}
        errors = {}
        if user_input is not None:
            if not valid_url(user_input.get(CONF_SEARCH_URL, "")):
                errors[CONF_SEARCH_URL] = "search_url"
            else:
                return self.async_create_entry(
                    title="Assist Search Router", data={}, options=user_input
                )
        return self.async_show_form(
            step_id="user",
            data_schema=schema(user_input if user_input is not None else defaults),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return RouterOptions()


class RouterOptions(OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            if not valid_url(user_input.get(CONF_SEARCH_URL, "")):
                errors[CONF_SEARCH_URL] = "search_url"
            else:
                return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=schema(
                user_input if user_input is not None else dict(self.config_entry.options)
            ),
            errors=errors,
        )
