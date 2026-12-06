"""NetDaemon entity."""
from awesomeversion import AwesomeVersion
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from .const import (
    ATTR_ATTRIBUTES,
    ATTR_ICON,
    ATTR_UNIT,
    DOMAIN,
    INTEGRATION_VERSION,
    NAME,
    ND_ID,
)


def nd_unique_id(nd_entity_id: str) -> str:
    """Return the unique ID of the entity NetDaemon created as nd_entity_id."""
    return f"{ND_ID}_{nd_entity_id.split('.', 1)[1]}"


class NetDaemonEntity(CoordinatorEntity):
    """NetDaemon entity."""

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        nd_entity_id: str,
    ) -> None:
        """Initialize.

        nd_entity_id is the entity ID NetDaemon created the entity with. Data is keyed
        on it, so lookups keep working when Home Assistant assigns or the user picks
        another entity ID. It is also the suggested entity ID for new entities.
        """
        super().__init__(coordinator)
        self._coordinator = coordinator
        self._nd_entity_id = nd_entity_id
        self._name = nd_entity_id.split(".", 1)[1]
        self.entity_id = nd_entity_id

    def _data_point(self, key, default=None):
        if not self.available:
            return default

        return self._coordinator.data.get(self._nd_entity_id, {}).get(key, default)

    @property
    def name(self):
        """Return the name of the sensor."""
        return self._name

    @property
    def unique_id(self):
        """Return a unique ID to use for this sensor."""
        return nd_unique_id(self._nd_entity_id)

    @property
    def unit_of_measurement(self):
        """Return the unit of measurement."""
        return self._data_point(ATTR_UNIT)

    @property
    def available(self) -> bool:
        return (
            super().available
            and bool(self._coordinator.data)
            and self._nd_entity_id in self._coordinator.data
        )

    @property
    def icon(self):
        """Return the icon."""
        return self._data_point(ATTR_ICON)

    @property
    def device_info(self):
        """Return device information about NetDaemon."""
        info = {
            "identifiers": {(DOMAIN, ND_ID)},
            "name": NAME,
            "sw_version": INTEGRATION_VERSION,
            "manufacturer": "netdaemon.xyz",
        }
        # LEGACY can be removed when min HA version is 2021.12
        if AwesomeVersion(HA_VERSION) >= "2021.12.0b0":
            # pylint: disable=import-outside-toplevel
            from homeassistant.helpers.device_registry import DeviceEntryType

            info["entry_type"] = DeviceEntryType.SERVICE
        else:
            info["entry_type"] = "service"
        return info

    @property
    def extra_state_attributes(self):
        """Return attributes for the sensor."""
        attributes = {"integration": DOMAIN}
        attributes.update(self._data_point(ATTR_ATTRIBUTES, {}) or {})
        return attributes

    @callback
    def _schedule_immediate_update(self):
        self.async_schedule_update_ha_state(True)
