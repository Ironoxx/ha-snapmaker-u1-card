// 2.5.0b3 (#23): the card reads printer values only from the integration's machine sensor
// (values/attrs keyed like the Moonraker integration's entities) and controls the printer only
// through machine_command. Most tests describe the printer as Moonraker-integration entities
// (<domain>.snapmaker_u1_<key>); asMachine() turns those into that one machine sensor, so the
// fixtures stay readable. The Moonraker entities stay in the states: the card must ignore them.
const MACHINE_ID = "sensor.snapmaker_u1_card_maschine";

/** The fixture's Moonraker prefix (as the card detected it before 2.5.0b3). */
function detect(reg) {
  const hit = Object.values(reg).find((e) => e.platform === "moonraker" && /^sensor\..+_printer_state$/.test(e.entity_id));
  return hit ? hit.entity_id.slice("sensor.".length, -"_printer_state".length) : "snapmaker_u1";
}

function asMachine(states, reg, { prefix = detect(reg), entry = "E1" } = {}) {
  const out = JSON.parse(JSON.stringify(states));
  const values = {};
  const attrs = {};
  for (const [id, st] of Object.entries(states)) {
    const e = reg[id];
    const obj = id.slice(id.indexOf(".") + 1);
    if (!e || e.platform !== "moonraker" || !obj.startsWith(`${prefix}_`)) continue;
    if (st.state === "unavailable" || st.state === "unknown") continue; // printer off = no values
    const key = obj.slice(prefix.length + 1);
    values[key] = st.state;
    attrs[key] = st.attributes || {};
  }
  const entities = { ...reg };
  // a test with its own machine sensor: the Moonraker-style values fill in, its own win
  const ownId = Object.keys(reg).find((id) => reg[id].platform === "snapmaker_u1_card" && reg[id].translation_key === "machine");
  if (ownId && out[ownId]) {
    const a = out[ownId].attributes || (out[ownId].attributes = {});
    a.values = { ...values, ...(a.values || {}) };
    a.attrs = { ...attrs, ...(a.attrs || {}) };
  } else if (Object.keys(values).length) {
    if (ownId) delete entities[ownId]; // its state was removed by the test
    out[MACHINE_ID] = { entity_id: MACHINE_ID, state: values.printer_state || "ready",
      attributes: { values, attrs, entry_id: entry } };
    // same device as the integration's other entities (one printer per card, 2.4.1)
    const dev = (Object.values(reg).find((r) => r.platform === "snapmaker_u1_card" && r.device_id) || {}).device_id;
    entities[MACHINE_ID] = { entity_id: MACHINE_ID, platform: "snapmaker_u1_card", translation_key: "machine",
      ...(dev ? { device_id: dev } : {}) };
  }
  return { states: out, entities, services: { snapmaker_u1_card: { machine_command: {} } } };
}

module.exports = { asMachine, MACHINE_ID };
