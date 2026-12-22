"""2.6.2: stored images (previews, result photos, posters) need a login, a signed link or the token."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("homeassistant")

from homeassistant.core import HomeAssistant  # noqa: E402

from custom_components.snapmaker_u1_card import images  # noqa: E402
from tests.test_init import DOMAIN, mock_client  # noqa: E402,F401
from tests.test_power import _refresh, _setup, auto_enable, notifications  # noqa: E402,F401


async def test_images_are_protected(hass: HomeAssistant, hass_client, hass_client_no_auth, mock_client) -> None:
    entry = await _setup(hass)
    coord = entry.runtime_data
    folder = Path(hass.data[DOMAIN]["thumb_dir"]) / entry.entry_id / "results"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "20261220_134609.jpg").write_bytes(b"JPG")
    (folder.parent.parent / "secret.txt").write_text("x")
    url = f"/{DOMAIN}/thumbs/{entry.entry_id}/results/20261220_134609.jpg"
    anon, user = await hass_client_no_auth(), await hass_client()
    # the plain address from before: closed without a login, open with one (companion app)
    assert (await anon.get(url)).status == 403
    assert (await anon.get(f"{url}?token=wrong")).status == 403
    assert (await anon.get(url, headers={"Authorization": "Bearer wrong"})).status == 401
    assert (await user.get(url)).status == 200
    # with the token from the attributes (card) and with a signed link (notification)
    resp = await anon.get(coord.images.add(url))
    assert resp.status == 200 and await resp.read() == b"JPG"
    assert resp.headers["Cache-Control"].startswith("private")
    assert (await anon.get(images.signed(hass, url))).status == 200
    # a signature is only good for its own image
    assert (await anon.get(images.signed(hass, url).replace("134609", "134610"))).status == 403
    # nothing outside the printer's folder, no listing
    for bad in ("%2e%2e/secret.txt", "..%2fsecret.txt", "results", "results/none.jpg"):
        assert (await user.get(f"/{DOMAIN}/thumbs/{entry.entry_id}/{bad}")).status in (400, 404), bad
    assert (await user.get(f"/{DOMAIN}/thumbs/other/results/20261220_134609.jpg")).status == 404


def test_tokens_change_and_records_stay_plain() -> None:
    clock = [1000.0]
    with patch.object(images.time, "monotonic", lambda: clock[0]):
        t = images.ImageTokens()
        assert not t.valid(None) and not t.valid("")
        rec = {"thumb": f"/{DOMAIN}/thumbs/E/a.png", "name": "x", "list": [{"photo": f"/{DOMAIN}/thumbs/E/r.jpg"}], "n": 1}
        first = t.current
        out = t.add(rec)
        assert out["thumb"].endswith(f"a.png?token={first}") and out["list"][0]["photo"].endswith(first)
        assert out["name"] == "x" and out["n"] == 1 and "?" not in rec["thumb"], "the stored record stays as it is"
        assert t.add(out) == out, "never twice"
        clock[0] += images.TOKEN_CHANGE_S
        second = t.current
        assert second != first and t.valid(first) and t.valid(second)
        clock[0] += images.TOKEN_CHANGE_S
        assert t.current and not t.valid(first) and t.valid(second)


async def test_every_image_in_the_attributes_has_a_token(hass: HomeAssistant, hass_client_no_auth, mock_client) -> None:
    """No entity may hand out an address the card cannot open."""
    entry = await _setup(hass)
    coord = entry.runtime_data
    base = f"/{DOMAIN}/thumbs/{entry.entry_id}"
    coord._print_state["history"] = [{"name": "a", "file": "a.gcode", "result": "complete", "started": 1.0, "ended": 2.0,
                                      "thumb": f"{base}/a.png", "photo": f"{base}/results/a.jpg"}]
    await _refresh(hass, entry)
    found = []

    def walk(value) -> None:
        if isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, (list, tuple)):
            for v in value:
                walk(v)
        elif isinstance(value, str) and f"/{DOMAIN}/thumbs/" in value:
            found.append(value)
    for state in hass.states.async_all():
        walk(dict(state.attributes))
    assert any("/results/" in u for u in found) and len(found) >= 3
    assert all("?token=" in u for u in found), found
    client = await hass_client_no_auth()
    listed = [u for u in found if "/results/" not in u and "/a.png" not in u]
    assert (await client.get(listed[0])).status == 200
    assert "token=" not in str(coord._stored()), "storage keeps plain paths"
