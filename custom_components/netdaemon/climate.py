"""Climate platform for NetDaemon."""
from typing import TYPE_CHECKING

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    ATTR_HVAC_MODE,
    ATTR_HVAC_MODES,
    ATTR_FAN_MODE,
    ATTR_FAN_MODES,
    ATTR_CURRENT_TEMPERATURE,
    ATTR_TEMPERATURE,
)
from homeassistant.components.climate.const import ATTR_HUMIDITY
from homeassistant.const import ATTR_SUPPORTED_FEATURES

from .const import (
    ATTR_ATTRIBUTES,
    ATTR_CLIENT,
    ATTR_COORDINATOR,
    ATTR_ENTITY_ID,
    ATTR_STATE,
    DOMAIN,
    TEMP_CELSIUS,
    LOGGER,
    PLATFORM_CLIMATE,
    ATTR_TEMPERATURE_UNIT,
)
from .entity import NetDaemonEntity

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

    from .client import NetDaemonClient


async def async_setup_entry(
    hass: "HomeAssistant", _config_entry: "ConfigEntry", async_add_devices
) -> None:
    """Setup switch platform."""
    client: "NetDaemonClient" = hass.data[DOMAIN][ATTR_CLIENT]
    coordinator: "DataUpdateCoordinator" = hass.data[DOMAIN][ATTR_COORDINATOR]

    climate_entities = []
    for entity in client.entities:
        if entity.split(".")[0] == PLATFORM_CLIMATE:
            LOGGER.debug("Adding %s", entity)
            climate_entities.append(NetDaemonClimateEntity(coordinator, entity))

    if climate_entities:
        async_add_devices(climate_entities)


class NetDaemonClimateEntity(NetDaemonEntity, ClimateEntity):
    """NetDaemon ClimateEntity class."""

    @property
    def supported_features(self) -> ClimateEntityFeature:
        """Return the list of supported features."""
        return ClimateEntityFeature(
            self._data_point(ATTR_ATTRIBUTES, {}).get(ATTR_SUPPORTED_FEATURES, 0)
        )

    @property
    def native_temperature_unit(self) -> str:
        """Return the unit of measurement used by the platform."""
        return self._data_point(ATTR_ATTRIBUTES, {}).get(
            ATTR_TEMPERATURE_UNIT, TEMP_CELSIUS
        )

    @property
    def hvac_mode(self) -> str:
        """Return hvac operation ie. heat, cool mode.

        Need to be one of HVAC_MODE_*.
        """
        return self._data_point(ATTR_STATE, "off")

    @property
    def native_current_temperature(self) -> float:
        """Return the current temperature."""
        return self._data_point(ATTR_ATTRIBUTES, {}).get(ATTR_CURRENT_TEMPERATURE, 0.0)

    @property
    def native_target_temperature(self) -> float:
        """Return the temperature we try to reach."""
        return self._data_point(ATTR_ATTRIBUTES, {}).get(ATTR_TEMPERATURE, 0.0)

    @property
    def target_humidity(self) -> int:
        """Return the humidity we try to reach."""
        return self._data_point(ATTR_ATTRIBUTES, {}).get(ATTR_HUMIDITY, 0)

    @property
    def hvac_modes(self) -> list[str]:
        """Return the list of available hvac operation modes.

        Need to be a subset of HVAC_MODES.
        """
        return self._data_point(ATTR_ATTRIBUTES, {}).get(ATTR_HVAC_MODES, ["off"])

    @property
    def fan_modes(self) -> list[str]:
        """Return the list of available fan modes.

        Requires SUPPORT_FAN_MODE.
        """
        return self._data_point(ATTR_ATTRIBUTES, {}).get(ATTR_FAN_MODES, ["off"])

    async def async_set_temperature(self, **kwargs) -> None:
        """Set new target temperature."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        attributes = self._data_point(ATTR_ATTRIBUTES, {})
        attributes[ATTR_TEMPERATURE] = temperature
        await self.hass.data[DOMAIN][ATTR_CLIENT].entity_update(
            {
                ATTR_ENTITY_ID: self._nd_entity_id,
                ATTR_ATTRIBUTES: attributes,
            }
        )
        self.async_write_ha_state()

    async def async_set_humidity(self, humidity: int) -> None:
        """Set new target humidity."""
        attributes = self._data_point(ATTR_ATTRIBUTES, {})
        attributes[ATTR_HUMIDITY] = humidity
        await self.hass.data[DOMAIN][ATTR_CLIENT].entity_update(
            {
                ATTR_ENTITY_ID: self._nd_entity_id,
                ATTR_ATTRIBUTES: attributes,
            }
        )
        self.async_write_ha_state()

    async def async_set_fan_mode(self, fan_mode: str) -> None:
        """Set new target fan mode."""
        attributes = self._data_point(ATTR_ATTRIBUTES, {})
        attributes[ATTR_FAN_MODE] = fan_mode
        await self.hass.data[DOMAIN][ATTR_CLIENT].entity_update(
            {
                ATTR_ENTITY_ID: self._nd_entity_id,
                ATTR_ATTRIBUTES: attributes,
            }
        )
        self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: str) -> None:
        """Set new target hvac mode."""
        attributes = self._data_point(ATTR_ATTRIBUTES, {})
        attributes[ATTR_HVAC_MODE] = hvac_mode
        LOGGER.debug("Set hwac_mode %s %s", self._nd_entity_id, hvac_mode)
        await self.hass.data[DOMAIN][ATTR_CLIENT].entity_update(
            {
                ATTR_ENTITY_ID: self._nd_entity_id,
                ATTR_STATE: hvac_mode,
                ATTR_ATTRIBUTES: attributes,
            }
        )
        self.async_write_ha_state()
