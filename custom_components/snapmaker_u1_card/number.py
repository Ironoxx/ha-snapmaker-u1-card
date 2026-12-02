"""Number entities: flow (extrusion factor) and the top cover fans.

Flow is Klipper's M221 and may change during a print. The top cover fans only
exist while a cover is plugged in; their entities are added the first time the
firmware reports one (purifier.power_detected), so printers without a cover get
no dead entities.
2.5.0b3 (#22): the check windows of the camera's AI detection (frames, 1–20), off by default.
"""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import U1ConfigEntry
from .coordinator import U1Coordinator
from .machine import FLOW_MAX, FLOW_MIN, PURIFIER_TEMP_MAX
from .parsing import DEFECT_NUMBERS, DEFECT_WINDOW
from .sensor import (
    U1Entity,
    add_machine,
    add_when_chamber,
    add_when_defect,
    add_when_top_cover,
)


async def async_setup_entry(
    hass: HomeAssistant, entry: U1ConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add the flow number; the top cover fans once a cover is detected."""
    coordinator = entry.runtime_data
    async_add_entities([FlowNumber(coordinator)])
    add_when_top_cover(entry, lambda: async_add_entities(
        [TopCoverFanNumber(coordinator, "exhaust"), TopCoverFanNumber(coordinator, "inner"),
         TopCoverTargetNumber(coordinator)]))
    add_when_chamber(entry, lambda: async_add_entities([ChamberTargetNumber(coordinator)]))
    add_when_defect(entry, lambda: async_add_entities([DefectWindowNumber(coordinator, k) for k in DEFECT_NUMBERS]))
    # 2.0: target temperatures, part fan and speed factor without the Moonraker integration
    from .machine_entities import (
        PercentNumber,
        TargetNumber,
        heater_keys,
    )
    add_machine(entry, lambda m: {
        **{f"target_{k}": (lambda k=k: TargetNumber(coordinator, k)) for k in heater_keys(m)},
        **{k: (lambda k=k: PercentNumber(coordinator, k)) for k in ("fan_speed", "speed_factor") if k in m},
    }, async_add_entities)


class DefectWindowNumber(U1Entity, NumberEntity):
    """2.5.0b3 (#22): check window of one AI-detection kind (camera frames, 1–20).

    Rarely needed, so disabled by default; the printer stores the value itself.
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False
    _attr_native_min_value = DEFECT_WINDOW[0]
    _attr_native_max_value = DEFECT_WINDOW[1]
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: U1Coordinator, key: str) -> None:
        super().__init__(coordinator, f"pref_{key}")
        self._key = key
        self._attr_translation_key = key

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.preferences.get(self._key)

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_preference(self._key, int(value))


class FlowNumber(U1Entity, NumberEntity):
    """Flow in percent (M221); 100 % = as sliced."""

    _attr_translation_key = "flow_factor"
    _attr_icon = "mdi:water-percent"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = FLOW_MIN
    _attr_native_max_value = FLOW_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: U1Coordinator) -> None:
        super().__init__(coordinator, "flow_factor")

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.flow is not None

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.flow

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_flow(value)


class TopCoverFanNumber(U1Entity, NumberEntity):
    """Exhaust or circulation fan of the top cover in percent."""

    _attr_icon = "mdi:fan"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: U1Coordinator, fan: str) -> None:
        super().__init__(coordinator, f"top_cover_{fan}")
        self._fan = fan
        self._attr_translation_key = f"top_cover_{fan}"

    @property
    def available(self) -> bool:
        p = self.coordinator.data.purifier if self.coordinator.data else None
        return super().available and bool(p and p.get("present"))

    @property
    def native_value(self) -> float | None:
        p = self.coordinator.data.purifier or {}
        return p.get(self._fan)

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_purifier_fan(self._fan, value)


class TopCoverTargetNumber(U1Entity, NumberEntity):
    """Chamber target of the top cover modes in °C (DESIRE_TEMP); applied with the current mode."""

    _attr_translation_key = "top_cover_target"
    _attr_icon = "mdi:thermometer-chevron-up"
    _attr_native_unit_of_measurement = "°C"
    _attr_native_min_value = 0
    _attr_native_max_value = PURIFIER_TEMP_MAX
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: U1Coordinator) -> None:
        super().__init__(coordinator, "top_cover_target")

    @property
    def available(self) -> bool:
        p = self.coordinator.data.purifier if self.coordinator.data else None
        return super().available and bool(p and p.get("present") and p.get("mode") not in (None, "idle", "unknown"))

    @property
    def native_value(self) -> float | None:
        return (self.coordinator.data.purifier or {}).get("desired_temp")

    async def async_set_native_value(self, value: float) -> None:
        mode = (self.coordinator.data.purifier or {}).get("mode")
        await self.coordinator.async_set_purifier_mode(mode, value)


class ChamberTargetNumber(U1Entity, NumberEntity):
    """Chamber heater target in °C; 0 = off. Allowed during a print (slicer M141 does the same)."""

    _attr_translation_key = "chamber_target"
    _attr_icon = "mdi:heat-wave"
    _attr_native_unit_of_measurement = "°C"
    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: U1Coordinator) -> None:
        super().__init__(coordinator, "chamber_target")

    @property
    def native_max_value(self) -> float:
        return float((self.coordinator.chamber_heater or {}).get("max") or 80)

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.chamber is not None

    @property
    def native_value(self) -> float | None:
        return (self.coordinator.data.chamber or {}).get("target")

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_chamber(value)

