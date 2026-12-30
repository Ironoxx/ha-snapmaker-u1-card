"""Voice control through Assist.

The integration registers its intents and writes matching sentences to
``/config/custom_sentences/<lang>/snapmaker_u1_card.yaml``. A file is written
when it is missing, or replaced when it is exactly a version this integration
shipped earlier (by SHA-256); a file you edited is never touched.

Intents:

* status – "How far is the printer?" (progress, layer, remaining, finish time)
* pause / resume – the running print
* 2.5: filament – "Which filament is in head 2?" (material, vendor, spool, rest)
* 2.5: queue – "What is in the queue?"
* 2.5: maintenance – "Is maintenance due?"
* 2.5: temperature – "How hot is the bed / the chamber / the nozzle?"

2.5: sentences and answers in German, English, Spanish, French, Italian, Dutch,
Portuguese and Turkish. With several printers every printer answers, prefixed
with its device name (naming.py).

Deliberately not by voice: cancelling, starting a job (is the bed clear?), the
emergency stop and switching off – there is no way to ask back. The chamber
light is Home Assistant's own light entity, so the built-in "turn on …" works.

Performance: every answer comes from the data the coordinator already has;
no intent asks the printer (pause/resume send the command, nothing else).
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from . import naming
from .api import MoonrakerError
from .const import DOMAIN
from .i18n import lang_code

_LOGGER = logging.getLogger(__name__)

INTENT_STATUS = "SnapmakerU1Status"
INTENT_PAUSE = "SnapmakerU1Pause"
INTENT_RESUME = "SnapmakerU1Resume"
INTENT_FILAMENT = "SnapmakerU1Filament"
INTENT_QUEUE = "SnapmakerU1Queue"
INTENT_MAINTENANCE = "SnapmakerU1Maintenance"
INTENT_TEMPERATURE = "SnapmakerU1Temperature"
MARKER = "# snapmaker_u1_card: automatisch erzeugt"
FILENAME = f"{DOMAIN}.yaml"

# ── Sentences ───────────────────────────────────────────────────────────────
# {head} is 1-4, {heater} bed | chamber | nozzle (lists below, per language).
_DE = f"""{MARKER} – eigene Aenderungen bleiben erhalten.
language: "de"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "wie weit ist [der] (drucker|3D-drucker|3D drucker)"
          - "wie lange (braucht|druckt) [der] (drucker|3D-drucker|3D drucker) [noch]"
          - "wann ist [der] (drucker|3D-drucker|3D drucker) fertig"
          - "was macht [der] (drucker|3D-drucker|3D drucker)"
          - "was druckt [der] (drucker|3D-drucker|3D drucker)"
          - "(status|stand) [vom|des] (drucker|druckers|3D-drucker|3D-druckers)"
          - "wie weit ist [der] druck"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(pausiere|pausier|halte) [den] (drucker|3D-drucker|3D drucker) [an]"
          - "(drucker|3D-drucker|3D drucker) pausieren"
          - "(pausiere|pausier) [den] druck"
          - "druck pausieren"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "setze [den] (drucker|3D-drucker|3D drucker) fort"
          - "setze [den] druck fort"
          - "(drucker|3D-drucker|3D drucker) fortsetzen"
          - "druck fortsetzen"
          - "(drucke|druck) weiter"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "(welches|was für) filament (ist|steckt|liegt) in kopf {{head}}"
          - "was (ist|steckt) in kopf {{head}}"
          - "(welches|welche) (filament|filamente|spulen) (sind|ist) (im|in dem|in den) (drucker|druckköpfen|köpfen)"
          - "(welches|was für) filament (ist|steckt) im drucker"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "was (steht|ist) in der warteschlange"
          - "(welche|was für) (aufträge|drucke) (stehen an|sind geplant|warten)"
          - "was (wird|druckt der drucker) als nächstes [gedruckt]"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "(ist|steht) [eine] wartung [am drucker] (fällig|an)"
          - "muss [ich] [am] drucker [etwas] gewartet werden"
          - "(welche|was für) wartung ist fällig"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "wie (warm|heiß|heiss) ist (das|die|der) {{heater}} [vom drucker|des druckers]"
          - "(temperatur|wie viel grad hat) (das|die|der) {{heater}} [vom drucker|des druckers]"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(bett|druckbett)"
        out: "bed"
      - in: "(kammer|bauraum|innenraum)"
        out: "chamber"
      - in: "(düse|duese|druckkopf|kopf|hotend)"
        out: "nozzle"
"""

_EN = f"""{MARKER} – your own changes are kept.
language: "en"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "how far [along] is the [3D] printer"
          - "how long until the print is (done|finished)"
          - "when (is|will) the [3D] printer [be] (done|finished)"
          - "what is the [3D] printer (doing|printing)"
          - "[3D] printer status"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "pause the [3D] (printer|print)"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(resume|continue) the [3D] (printer|print)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "(which|what) filament is in head {{head}}"
          - "what is (in|loaded in) head {{head}}"
          - "(which|what) (filament|filaments|spools) (is|are) (in|loaded in) the [3D] printer"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "what is in the [print] queue"
          - "what (is|will be) printed next"
          - "which (jobs|prints) are (planned|waiting)"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "is [any] maintenance due [on the printer]"
          - "does the printer need maintenance"
          - "what maintenance is due"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "how (hot|warm) is the [printer] {{heater}}"
          - "what is the [printer] {{heater}} temperature"
          - "[printer] {{heater}} temperature"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(bed|build plate)"
        out: "bed"
      - in: "chamber"
        out: "chamber"
      - in: "(nozzle|hotend|print head)"
        out: "nozzle"
"""

_ES = f"""{MARKER} – tus cambios se conservan.
language: "es"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "(cómo va|cómo está) la impresora [3D]"
          - "cuánto le falta a la impresora [3D]"
          - "cuándo (termina|acaba) la impresora [3D]"
          - "(qué está haciendo|qué imprime) la impresora [3D]"
          - "estado de la impresora [3D]"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(pausa|pausar) la (impresora|impresión)"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(reanuda|reanudar|continúa|continuar) la (impresora|impresión)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "qué filamento (hay|está) en el cabezal {{head}}"
          - "qué hay en el cabezal {{head}}"
          - "qué (filamento|filamentos|bobinas) (hay|tiene) (en la impresora|la impresora)"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "qué hay en la cola [de impresión]"
          - "qué se imprime después"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "(hay|toca) [algún] mantenimiento [pendiente]"
          - "necesita mantenimiento la impresora"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "qué temperatura tiene (la|el) {{heater}}"
          - "(cómo de caliente|qué tan caliente) está (la|el) {{heater}}"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(cama|base)"
        out: "bed"
      - in: "(cámara|recinto)"
        out: "chamber"
      - in: "(boquilla|cabezal|hotend)"
        out: "nozzle"
"""

_FR = f"""{MARKER} – vos modifications sont conservées.
language: "fr"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "où en est l'imprimante [3D]"
          - "combien de temps (reste-t-il|il reste) [à l'impression]"
          - "quand l'imprimante [3D] (a-t-elle fini|aura fini|termine)"
          - "(que fait|qu'imprime) l'imprimante [3D]"
          - "état de l'imprimante [3D]"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(mets|mettre) (l'imprimante|l'impression) en pause"
          - "pause (l'imprimante|l'impression)"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(reprends|reprendre) (l'imprimante|l'impression)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "quel filament (est|y a-t-il) dans la tête {{head}}"
          - "qu'y a-t-il dans la tête {{head}}"
          - "quels (filaments|bobines) (sont|y a-t-il) dans l'imprimante"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "qu'y a-t-il dans la file [d'attente]"
          - "qu'est-ce qui sera imprimé ensuite"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "(y a-t-il|faut-il faire) [un] entretien [sur l'imprimante]"
          - "l'imprimante a-t-elle besoin d'entretien"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "quelle est la température (du|de la) {{heater}}"
          - "(le|la) {{heater}} est à combien"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(lit|plateau)"
        out: "bed"
      - in: "(chambre|enceinte|caisson)"
        out: "chamber"
      - in: "(buse|tête|hotend)"
        out: "nozzle"
"""

_IT = f"""{MARKER} – le tue modifiche vengono mantenute.
language: "it"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "a che punto è la stampante [3D]"
          - "quanto manca alla (stampante|stampa)"
          - "quando (finisce|ha finito) la (stampante|stampa)"
          - "(cosa fa|cosa stampa) la stampante [3D]"
          - "stato della stampante [3D]"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(metti|mettere) in pausa la (stampante|stampa)"
          - "pausa la (stampante|stampa)"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(riprendi|riprendere|continua) la (stampante|stampa)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "che filamento c'è nella testina {{head}}"
          - "cosa c'è nella testina {{head}}"
          - "quali (filamenti|bobine) ci sono nella stampante"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "cosa c'è in coda [di stampa]"
          - "cosa si stampa dopo"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "c'è [una] manutenzione da fare"
          - "la stampante ha bisogno di manutenzione"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "che temperatura ha (il|la) {{heater}}"
          - "quanto è (calda|caldo) (il|la) {{heater}}"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(piano|piatto)"
        out: "bed"
      - in: "camera"
        out: "chamber"
      - in: "(ugello|testina|hotend)"
        out: "nozzle"
"""

_NL = f"""{MARKER} – je eigen wijzigingen blijven behouden.
language: "nl"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "hoe ver is de [3D] printer"
          - "hoe lang (duurt|doet) de [3D] printer [er] nog [over]"
          - "wanneer is de [3D] printer klaar"
          - "wat (doet|print) de [3D] printer"
          - "status van de [3D] printer"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(pauzeer|pauzeren) de (printer|print)"
          - "zet de (printer|print) op pauze"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(hervat|hervatten|ga verder met) de (printer|print)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "welk filament zit in kop {{head}}"
          - "wat zit er in kop {{head}}"
          - "welke (filamenten|spoelen) zitten in de printer"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "wat staat er in de wachtrij"
          - "wat wordt er hierna geprint"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "is er onderhoud nodig [aan de printer]"
          - "moet de printer onderhouden worden"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "hoe (warm|heet) is (het|de) {{heater}}"
          - "wat is de temperatuur van (het|de) {{heater}}"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(bed|printbed)"
        out: "bed"
      - in: "(kamer|behuizing)"
        out: "chamber"
      - in: "(nozzle|spuitmond|printkop|hotend)"
        out: "nozzle"
"""

_PT = f"""{MARKER} – as tuas alterações são mantidas.
language: "pt"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "como (vai|está) a impressora [3D]"
          - "quanto falta para a (impressora|impressão)"
          - "quando (acaba|termina) a (impressora|impressão)"
          - "o que (está a fazer|está fazendo|imprime) a impressora [3D]"
          - "estado da impressora [3D]"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(pausa|pausar) a (impressora|impressão)"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(retoma|retomar|continua|continuar) a (impressora|impressão)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "que filamento (está|há) na cabeça {{head}}"
          - "o que (está|há) na cabeça {{head}}"
          - "que (filamentos|bobinas) (estão|há) na impressora"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "o que (está|há) na fila [de impressão]"
          - "o que (é impresso|vai ser impresso) a seguir"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "(há|é preciso fazer) [alguma] manutenção"
          - "a impressora precisa de manutenção"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "qual é a temperatura (da|do) {{heater}}"
          - "quão (quente|quentes) está (a|o) {{heater}}"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(base|mesa|cama)"
        out: "bed"
      - in: "(câmara|camara)"
        out: "chamber"
      - in: "(bico|cabeça|hotend)"
        out: "nozzle"
"""

_TR = f"""{MARKER} – kendi değişiklikleriniz korunur.
language: "tr"
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "yazıcı ne durumda"
          - "yazıcının ne kadar süresi kaldı"
          - "yazıcı ne zaman bitecek"
          - "yazıcı ne (yapıyor|yazdırıyor)"
          - "yazıcı durumu"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "(yazıcıyı|baskıyı) duraklat"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(yazıcıyı|baskıyı) (devam ettir|sürdür)"
          - "baskıya devam et"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "{{head}} numaralı kafada hangi filament var"
          - "kafa {{head}} içinde ne var"
          - "yazıcıda hangi (filamentler|makaralar) var"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "kuyrukta ne var"
          - "sırada ne (var|basılacak)"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "bakım (gerekiyor mu|zamanı geldi mi)"
          - "yazıcının bakıma ihtiyacı var mı"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "{{heater}} (sıcaklığı ne|kaç derece)"
          - "{{heater}} ne kadar sıcak"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(tabla|tablanın)"
        out: "bed"
      - in: "(hazne|kabin|haznenin|kabinin)"
        out: "chamber"
      - in: "(nozul|nozulun|kafa|kafanın)"
        out: "nozzle"
"""

# Chinese: Assist's own language code is zh-CN, and sentences come without spaces
_ZH = f"""{MARKER} – 您的更改会保留。
language: "zh-CN"
settings:
  ignore_whitespace: true
intents:
  {INTENT_STATUS}:
    data:
      - sentences:
          - "[3D]打印机(状态|怎么样了|进度如何)"
          - "[3D]打印机[现在](在做什么|在打印什么)"
          - "打印[还](要|需要)多久[完成]"
          - "打印(进度|进度如何|到哪了)"
          - "[3D]打印机什么时候[打印](完成|结束)"
  {INTENT_PAUSE}:
    data:
      - sentences:
          - "暂停([3D]打印机|打印)"
  {INTENT_RESUME}:
    data:
      - sentences:
          - "(继续|恢复)([3D]打印机|打印)"
  {INTENT_FILAMENT}:
    data:
      - sentences:
          - "打印头{{head}}[里](是什么|有什么|装的什么)耗材"
          - "[3D]打印机[里](有什么|有哪些|装了什么)(耗材|料盘)"
  {INTENT_QUEUE}:
    data:
      - sentences:
          - "[打印]队列[里](有什么|有哪些任务)"
          - "(接下来|下一个)打印什么"
  {INTENT_MAINTENANCE}:
    data:
      - sentences:
          - "[3D]打印机[是否]需要维护[吗]"
          - "[3D]打印机有什么需要维护"
  {INTENT_TEMPERATURE}:
    data:
      - sentences:
          - "[打印机][的]{{heater}}[的]温度[是多少]"
          - "[打印机][的]{{heater}}(多少度|有多热)"
lists:
  head:
    range:
      from: 1
      to: 4
  heater:
    values:
      - in: "(热床|打印板)"
        out: "bed"
      - in: "(腔室|机箱)"
        out: "chamber"
      - in: "(喷嘴|打印头)"
        out: "nozzle"
"""

SENTENCES = {"de": _DE, "en": _EN, "es": _ES, "fr": _FR, "it": _IT, "nl": _NL, "pt": _PT, "tr": _TR,
             "zh-CN": _ZH}

# ── Answers ─────────────────────────────────────────────────────────────────
STATE_WORDS = {
    "de": {"standby": "bereit", "printing": "druckt", "paused": "pausiert", "complete": "fertig",
           "cancelled": "abgebrochen", "error": "im Fehlerzustand"},
    "en": {"standby": "ready", "printing": "printing", "paused": "paused", "complete": "finished",
           "cancelled": "cancelled", "error": "in an error state"},
    "es": {"standby": "lista", "printing": "imprimiendo", "paused": "en pausa", "complete": "terminada",
           "cancelled": "cancelada", "error": "en estado de error"},
    "fr": {"standby": "prête", "printing": "en impression", "paused": "en pause", "complete": "terminée",
           "cancelled": "annulée", "error": "en erreur"},
    "it": {"standby": "pronta", "printing": "in stampa", "paused": "in pausa", "complete": "finita",
           "cancelled": "annullata", "error": "in errore"},
    "nl": {"standby": "gereed", "printing": "aan het printen", "paused": "gepauzeerd", "complete": "klaar",
           "cancelled": "geannuleerd", "error": "in een foutstatus"},
    "pt": {"standby": "pronta", "printing": "a imprimir", "paused": "em pausa", "complete": "terminada",
           "cancelled": "cancelada", "error": "em erro"},
    "tr": {"standby": "hazır", "printing": "yazdırıyor", "paused": "duraklatıldı", "complete": "bitti",
           "cancelled": "iptal edildi", "error": "hata durumunda"},
    "zh": {"standby": "已就绪", "printing": "正在打印", "paused": "已暂停", "complete": "已完成",
           "cancelled": "已取消", "error": "处于错误状态"},
}

T: dict[str, dict[str, str]] = {
    "de": {
        "none": "Kein Snapmaker U1 eingerichtet.", "off": "Der Drucker ist aus oder nicht erreichbar.",
        "state": "Der Drucker ist {word}.", "last": " Zuletzt gedruckt: {name}.", "the_print": "der Druck",
        "at": "{name} ist bei {pct} Prozent", "paused_at": "{name} ist pausiert bei {pct} Prozent",
        "layer": "Schicht {layer} von {total}", "left_h": "noch etwa {h} Stunden {m} Minuten",
        "left_m": "noch etwa {m} Minuten", "eta": "fertig gegen {time}",
        "already_paused": "Der Druck ist bereits pausiert.", "already_running": "Der Druck läuft bereits.",
        "nothing": "Es läuft gerade kein Druck.", "not_paused": "Der Druck ist nicht pausiert.",
        "no_reaction": "Der Drucker hat nicht reagiert.", "pausing": "Druck wird pausiert.",
        "resuming": "Druck wird fortgesetzt.",
        "head": "Kopf {n}", "empty": "{head} ist leer.", "loaded": "{head}: {fil}",
        "spool": ", Spule {id} {name} mit {rest} Gramm", "spool_norest": ", Spule {id} {name}",
        "no_heads": "Keine Köpfe gemeldet.",
        "queue_empty": "Die Warteschlange ist leer.", "queue": "{n} in der Warteschlange: {list}.",
        "queue_at": "{name} um {time}", "queue_after": "{name} direkt danach",
        "maint_none": "Keine Wartung fällig.", "maint": "Fällig: {list}.",
        "tool_changer": "Werkzeugwechsler",
        "temp": "{what} hat {t} Grad", "temp_target": "{what} hat {t} Grad, Ziel {g} Grad",
        "bed": "Das Bett", "chamber": "Die Kammer", "nozzle": "Kopf {n}",
        "no_chamber": "Keine Kammertemperatur vorhanden.",
        "no_temp": "Keine Temperaturen gemeldet.",
    },
    "en": {
        "none": "No Snapmaker U1 set up.", "off": "The printer is off or unreachable.",
        "state": "The printer is {word}.", "last": " Last print: {name}.", "the_print": "the print",
        "at": "{name} is at {pct} percent", "paused_at": "{name} is paused at {pct} percent",
        "layer": "layer {layer} of {total}", "left_h": "about {h} hours {m} minutes left",
        "left_m": "about {m} minutes left", "eta": "done around {time}",
        "already_paused": "The print is already paused.", "already_running": "The print is already running.",
        "nothing": "Nothing is printing right now.", "not_paused": "The print is not paused.",
        "no_reaction": "The printer did not respond.", "pausing": "Pausing the print.",
        "resuming": "Resuming the print.",
        "head": "Head {n}", "empty": "{head} is empty.", "loaded": "{head}: {fil}",
        "spool": ", spool {id} {name} with {rest} grams", "spool_norest": ", spool {id} {name}",
        "no_heads": "No heads reported.",
        "queue_empty": "The queue is empty.", "queue": "{n} in the queue: {list}.",
        "queue_at": "{name} at {time}", "queue_after": "{name} right after",
        "maint_none": "No maintenance due.", "maint": "Due: {list}.",
        "tool_changer": "tool changer",
        "temp": "{what} is at {t} degrees", "temp_target": "{what} is at {t} degrees, target {g} degrees",
        "bed": "The bed", "chamber": "The chamber", "nozzle": "Head {n}",
        "no_chamber": "No chamber temperature available.",
        "no_temp": "No temperatures reported.",
    },
    "es": {
        "none": "No hay ninguna Snapmaker U1 configurada.", "off": "La impresora está apagada o no responde.",
        "state": "La impresora está {word}.", "last": " Última impresión: {name}.", "the_print": "la impresión",
        "at": "{name} va por el {pct} por ciento", "paused_at": "{name} está en pausa al {pct} por ciento",
        "layer": "capa {layer} de {total}", "left_h": "faltan unas {h} horas y {m} minutos",
        "left_m": "faltan unos {m} minutos", "eta": "termina hacia las {time}",
        "already_paused": "La impresión ya está en pausa.", "already_running": "La impresión ya está en marcha.",
        "nothing": "Ahora no se está imprimiendo nada.", "not_paused": "La impresión no está en pausa.",
        "no_reaction": "La impresora no ha respondido.", "pausing": "Pausando la impresión.",
        "resuming": "Reanudando la impresión.",
        "head": "Cabezal {n}", "empty": "{head} está vacío.", "loaded": "{head}: {fil}",
        "spool": ", bobina {id} {name} con {rest} gramos", "spool_norest": ", bobina {id} {name}",
        "no_heads": "No hay cabezales.",
        "queue_empty": "La cola está vacía.", "queue": "{n} en la cola: {list}.",
        "queue_at": "{name} a las {time}", "queue_after": "{name} justo después",
        "maint_none": "No hay mantenimiento pendiente.", "maint": "Pendiente: {list}.",
        "tool_changer": "cambiador de herramientas",
        "temp": "{what} está a {t} grados", "temp_target": "{what} está a {t} grados, objetivo {g} grados",
        "bed": "La cama", "chamber": "La cámara", "nozzle": "El cabezal {n}",
        "no_chamber": "No hay temperatura de cámara.",
        "no_temp": "No hay temperaturas.",
    },
    "fr": {
        "none": "Aucune Snapmaker U1 configurée.", "off": "L'imprimante est éteinte ou injoignable.",
        "state": "L'imprimante est {word}.", "last": " Dernière impression : {name}.", "the_print": "l'impression",
        "at": "{name} en est à {pct} pour cent", "paused_at": "{name} est en pause à {pct} pour cent",
        "layer": "couche {layer} sur {total}", "left_h": "encore environ {h} heures {m} minutes",
        "left_m": "encore environ {m} minutes", "eta": "fini vers {time}",
        "already_paused": "L'impression est déjà en pause.", "already_running": "L'impression est déjà en cours.",
        "nothing": "Rien n'est en cours d'impression.", "not_paused": "L'impression n'est pas en pause.",
        "no_reaction": "L'imprimante n'a pas répondu.", "pausing": "Mise en pause de l'impression.",
        "resuming": "Reprise de l'impression.",
        "head": "Tête {n}", "empty": "{head} est vide.", "loaded": "{head} : {fil}",
        "spool": ", bobine {id} {name} avec {rest} grammes", "spool_norest": ", bobine {id} {name}",
        "no_heads": "Aucune tête signalée.",
        "queue_empty": "La file d'attente est vide.", "queue": "{n} dans la file : {list}.",
        "queue_at": "{name} à {time}", "queue_after": "{name} juste après",
        "maint_none": "Aucun entretien à faire.", "maint": "À faire : {list}.",
        "tool_changer": "changeur d'outils",
        "temp": "{what} est à {t} degrés", "temp_target": "{what} est à {t} degrés, cible {g} degrés",
        "bed": "Le plateau", "chamber": "La chambre", "nozzle": "La tête {n}",
        "no_chamber": "Pas de température de chambre.",
        "no_temp": "Aucune température signalée.",
    },
    "it": {
        "none": "Nessuna Snapmaker U1 configurata.", "off": "La stampante è spenta o non raggiungibile.",
        "state": "La stampante è {word}.", "last": " Ultima stampa: {name}.", "the_print": "la stampa",
        "at": "{name} è al {pct} per cento", "paused_at": "{name} è in pausa al {pct} per cento",
        "layer": "strato {layer} di {total}", "left_h": "mancano circa {h} ore e {m} minuti",
        "left_m": "mancano circa {m} minuti", "eta": "finisce verso le {time}",
        "already_paused": "La stampa è già in pausa.", "already_running": "La stampa è già in corso.",
        "nothing": "Al momento non si stampa nulla.", "not_paused": "La stampa non è in pausa.",
        "no_reaction": "La stampante non ha risposto.", "pausing": "Metto in pausa la stampa.",
        "resuming": "Riprendo la stampa.",
        "head": "Testina {n}", "empty": "{head} è vuota.", "loaded": "{head}: {fil}",
        "spool": ", bobina {id} {name} con {rest} grammi", "spool_norest": ", bobina {id} {name}",
        "no_heads": "Nessuna testina segnalata.",
        "queue_empty": "La coda è vuota.", "queue": "{n} in coda: {list}.",
        "queue_at": "{name} alle {time}", "queue_after": "{name} subito dopo",
        "maint_none": "Nessuna manutenzione da fare.", "maint": "Da fare: {list}.",
        "tool_changer": "cambio utensile",
        "temp": "{what} è a {t} gradi", "temp_target": "{what} è a {t} gradi, obiettivo {g} gradi",
        "bed": "Il piano", "chamber": "La camera", "nozzle": "La testina {n}",
        "no_chamber": "Nessuna temperatura della camera.",
        "no_temp": "Nessuna temperatura segnalata.",
    },
    "nl": {
        "none": "Geen Snapmaker U1 ingesteld.", "off": "De printer staat uit of is niet bereikbaar.",
        "state": "De printer is {word}.", "last": " Laatste print: {name}.", "the_print": "de print",
        "at": "{name} is op {pct} procent", "paused_at": "{name} is gepauzeerd op {pct} procent",
        "layer": "laag {layer} van {total}", "left_h": "nog ongeveer {h} uur {m} minuten",
        "left_m": "nog ongeveer {m} minuten", "eta": "klaar rond {time}",
        "already_paused": "De print is al gepauzeerd.", "already_running": "De print loopt al.",
        "nothing": "Er wordt nu niets geprint.", "not_paused": "De print is niet gepauzeerd.",
        "no_reaction": "De printer reageerde niet.", "pausing": "Print wordt gepauzeerd.",
        "resuming": "Print wordt hervat.",
        "head": "Kop {n}", "empty": "{head} is leeg.", "loaded": "{head}: {fil}",
        "spool": ", spoel {id} {name} met {rest} gram", "spool_norest": ", spoel {id} {name}",
        "no_heads": "Geen koppen gemeld.",
        "queue_empty": "De wachtrij is leeg.", "queue": "{n} in de wachtrij: {list}.",
        "queue_at": "{name} om {time}", "queue_after": "{name} direct daarna",
        "maint_none": "Geen onderhoud nodig.", "maint": "Nodig: {list}.",
        "tool_changer": "gereedschapswisselaar",
        "temp": "{what} is {t} graden", "temp_target": "{what} is {t} graden, doel {g} graden",
        "bed": "Het bed", "chamber": "De kamer", "nozzle": "Kop {n}",
        "no_chamber": "Geen kamertemperatuur beschikbaar.",
        "no_temp": "Geen temperaturen gemeld.",
    },
    "pt": {
        "none": "Nenhuma Snapmaker U1 configurada.", "off": "A impressora está desligada ou inacessível.",
        "state": "A impressora está {word}.", "last": " Última impressão: {name}.", "the_print": "a impressão",
        "at": "{name} vai em {pct} por cento", "paused_at": "{name} está em pausa a {pct} por cento",
        "layer": "camada {layer} de {total}", "left_h": "faltam cerca de {h} horas e {m} minutos",
        "left_m": "faltam cerca de {m} minutos", "eta": "termina por volta das {time}",
        "already_paused": "A impressão já está em pausa.", "already_running": "A impressão já está a decorrer.",
        "nothing": "Neste momento não se está a imprimir nada.", "not_paused": "A impressão não está em pausa.",
        "no_reaction": "A impressora não respondeu.", "pausing": "A pausar a impressão.",
        "resuming": "A retomar a impressão.",
        "head": "Cabeça {n}", "empty": "{head} está vazia.", "loaded": "{head}: {fil}",
        "spool": ", bobina {id} {name} com {rest} gramas", "spool_norest": ", bobina {id} {name}",
        "no_heads": "Nenhuma cabeça indicada.",
        "queue_empty": "A fila está vazia.", "queue": "{n} na fila: {list}.",
        "queue_at": "{name} às {time}", "queue_after": "{name} logo a seguir",
        "maint_none": "Nenhuma manutenção pendente.", "maint": "Pendente: {list}.",
        "tool_changer": "trocador de ferramentas",
        "temp": "{what} está a {t} graus", "temp_target": "{what} está a {t} graus, alvo {g} graus",
        "bed": "A base", "chamber": "A câmara", "nozzle": "A cabeça {n}",
        "no_chamber": "Sem temperatura da câmara.",
        "no_temp": "Nenhuma temperatura indicada.",
    },
    "tr": {
        "none": "Kurulu bir Snapmaker U1 yok.", "off": "Yazıcı kapalı veya erişilemiyor.",
        "state": "Yazıcı {word}.", "last": " Son baskı: {name}.", "the_print": "baskı",
        "at": "{name} yüzde {pct}", "paused_at": "{name} yüzde {pct} noktasında duraklatıldı",
        "layer": "katman {layer} / {total}", "left_h": "yaklaşık {h} saat {m} dakika kaldı",
        "left_m": "yaklaşık {m} dakika kaldı", "eta": "{time} civarında bitiyor",
        "already_paused": "Baskı zaten duraklatıldı.", "already_running": "Baskı zaten sürüyor.",
        "nothing": "Şu anda yazdırılan bir şey yok.", "not_paused": "Baskı duraklatılmadı.",
        "no_reaction": "Yazıcı yanıt vermedi.", "pausing": "Baskı duraklatılıyor.",
        "resuming": "Baskı sürdürülüyor.",
        "head": "Kafa {n}", "empty": "{head} boş.", "loaded": "{head}: {fil}",
        "spool": ", makara {id} {name}, {rest} gram", "spool_norest": ", makara {id} {name}",
        "no_heads": "Kafa bildirilmedi.",
        "queue_empty": "Kuyruk boş.", "queue": "Kuyrukta {n}: {list}.",
        "queue_at": "{name} saat {time}", "queue_after": "{name} hemen ardından",
        "maint_none": "Bekleyen bakım yok.", "maint": "Bekleyen: {list}.",
        "tool_changer": "takım değiştirici",
        "temp": "{what} {t} derece", "temp_target": "{what} {t} derece, hedef {g} derece",
        "bed": "Tabla", "chamber": "Hazne", "nozzle": "Kafa {n}",
        "no_chamber": "Hazne sıcaklığı yok.",
        "no_temp": "Sıcaklık bildirilmedi.",
    },
    "zh": {
        "none": "未设置 Snapmaker U1。", "off": "打印机已关闭或无法访问。",
        "state": "打印机{word}。", "last": " 上次打印：{name}。", "the_print": "打印",
        "at": "{name}已完成百分之{pct}", "paused_at": "{name}暂停在百分之{pct}",
        "layer": "第 {layer} 层，共 {total} 层", "left_h": "还剩约 {h} 小时 {m} 分钟",
        "left_m": "还剩约 {m} 分钟", "eta": "预计 {time} 完成",
        "already_paused": "打印已经暂停。", "already_running": "打印已在进行中。",
        "nothing": "当前没有打印。", "not_paused": "打印没有暂停。",
        "no_reaction": "打印机没有响应。", "pausing": "正在暂停打印。",
        "resuming": "正在继续打印。",
        "head": "打印头 {n}", "empty": "{head}没有耗材。", "loaded": "{head}：{fil}",
        "spool": "，料盘 {id} {name}，剩余 {rest} 克", "spool_norest": "，料盘 {id} {name}",
        "no_heads": "没有打印头信息。",
        "queue_empty": "队列为空。", "queue": "队列中有 {n} 个：{list}。",
        "queue_at": "{name}，{time}", "queue_after": "{name}，紧接着",
        "maint_none": "没有需要维护的项目。", "maint": "需要维护：{list}。",
        "tool_changer": "换头装置",
        "temp": "{what}为 {t} 度", "temp_target": "{what}为 {t} 度，目标 {g} 度",
        "bed": "热床", "chamber": "腔室", "nozzle": "打印头 {n}",
        "no_chamber": "没有腔室温度。",
        "no_temp": "没有温度信息。",
    },
}


def lang_of(language: str | None) -> str:
    """Our language for an Assist language code ("de-CH" -> de), English as fallback."""
    return lang_code(language or "en")


def _t(lang: str, key: str, **kw: Any) -> str:
    return T[lang][key].format(**kw)


def _minutes(seconds: float) -> tuple[int, int]:
    total = max(1, round(seconds / 60))
    return divmod(total, 60)


def _clock(ts: float) -> str:
    """Epoch seconds as HH:MM in Home Assistant's time zone."""
    return dt_util.as_local(dt_util.utc_from_timestamp(ts)).strftime("%H:%M")


def status_speech(coord: Any, lang: str | bool) -> str:
    """Spoken answer for the status (also without a print). ``lang`` True/False = de/en (old callers)."""
    from .coordinator import remaining_seconds

    if isinstance(lang, bool):
        lang = "de" if lang else "en"
    data = coord.data or coord._prev
    if not data.online:
        return _t(lang, "off")
    state = coord.current_print_state() or "standby"
    active = coord._print_state.get("active") or {}
    name = active.get("name") or _t(lang, "the_print")
    if state not in ("printing", "paused"):
        last = (coord._print_state.get("last") or {}).get("name")
        word = STATE_WORDS[lang].get(state, state)
        return _t(lang, "state", word=word) + (_t(lang, "last", name=last) if last and state != "standby" else "")
    pct = round((data.progress or 0) * 100)
    parts = [_t(lang, "paused_at" if state == "paused" else "at", name=name, pct=pct)]
    if data.layer and data.total_layers:
        parts.append(_t(lang, "layer", layer=data.layer, total=data.total_layers))
    left = data.remaining if data.remaining is not None else remaining_seconds(data.print_duration, data.progress)
    if left is not None and state == "printing":
        h, m = _minutes(left)
        parts.append(_t(lang, "left_h", h=h, m=m) if h else _t(lang, "left_m", m=m))
        if data.eta:
            parts.append(_t(lang, "eta", time=_clock(data.eta)))
    return ", ".join(parts) + "."


def filament_speech(coord: Any, lang: str, head: int | None) -> str:
    """Material/vendor of one head (1-4) or of all loaded heads, with the Spoolman spool and its rest."""
    data = coord.data or coord._prev
    slots = list((data.slots if data else None) or [])
    if not slots:
        return _t(lang, "no_heads")
    spools = ((data.spoolman or {}).get("slots") or {}) if data else {}
    wanted = [s for s in slots if head is None or s.get("index") == head - 1]
    if head is not None and not wanted:
        return _t(lang, "empty", head=_t(lang, "head", n=head))
    out = []
    for slot in wanted:
        idx = slot.get("index", 0)
        label = _t(lang, "head", n=idx + 1)
        if not slot.get("loaded"):
            if head is not None:
                out.append(_t(lang, "empty", head=label))
            continue
        fil = " ".join(str(p) for p in (slot.get("vendor"), slot.get("type"), slot.get("sub_type"))
                       if p and str(p).upper() not in ("NONE", "GENERIC"))
        text = _t(lang, "loaded", head=label, fil=fil or "?")
        sp = spools.get(str(idx)) or spools.get(idx)
        if isinstance(sp, dict) and sp.get("id"):
            rest = sp.get("remaining_weight")
            text += (_t(lang, "spool", id=sp["id"], name=sp.get("name") or "", rest=round(rest))
                     if isinstance(rest, (int, float)) else _t(lang, "spool_norest", id=sp["id"], name=sp.get("name") or ""))
        out.append(text.replace("  ", " ") + ".")
    return " ".join(out) if out else _t(lang, "no_heads")


def queue_speech(coord: Any, lang: str) -> str:
    """Number of queued jobs and the first three with their start time ("right after")."""
    data = coord.data or coord._prev
    jobs = list((data.queue if data else None) or [])
    if not jobs:
        return _t(lang, "queue_empty")
    items = []
    for job in jobs[:3]:
        name = job.get("name") or job.get("file") or "?"
        if job.get("after_prev"):
            items.append(_t(lang, "queue_after", name=name))
        elif job.get("start_at"):
            items.append(_t(lang, "queue_at", name=name, time=_clock(job["start_at"])))
        else:
            items.append(name)
    return _t(lang, "queue", n=len(jobs), list=", ".join(items))


async def maintenance_speech(coord: Any, lang: str) -> str:
    """Due maintenance items in the answer's language (the option labels HA already has)."""
    from .stats import MAINTENANCE_ITEMS

    data = coord.data or coord._prev
    due = [m for m in ((data.maintenance if data else None) or []) if m.get("due")]
    if not due:
        return _t(lang, "maint_none")
    trans = await async_get_translations(coord.hass, "zh-Hans" if lang == "zh" else lang, "selector", [DOMAIN])
    names = []
    for m in due:
        if m["key"] not in MAINTENANCE_ITEMS:
            names.append(_t(lang, "tool_changer"))
            continue
        names.append(trans.get(f"component.{DOMAIN}.selector.maintenance_item.options.{m['key']}") or m["key"])
    return _t(lang, "maint", list=", ".join(names))


def temperature_speech(coord: Any, lang: str, heater: str | None) -> str:
    """Bed, chamber (heater or cavity sensor) or every nozzle that is warm or heating; all without a choice."""
    data = coord.data or coord._prev
    if data is None or not data.online:
        return _t(lang, "off")
    m = dict(data.machine or {})
    # without the live values (subscription not up yet) the regular poll's heater list:
    # extruder … extruder3, heater_bed in this order when all five report
    if "bed_temperature" not in m and len(data.temperatures) == 5:
        keys = ("extruder", "extruder1", "extruder2", "extruder3", "bed")
        for i, key in enumerate(keys):
            m[f"{key}_temperature"] = data.temperatures[i]
            if len(data.targets) == 5:
                m[f"{key}_target"] = data.targets[i]

    def say(what: str, t: Any, g: Any) -> str | None:
        if not isinstance(t, (int, float)):
            return None
        if isinstance(g, (int, float)) and g > 0:
            return _t(lang, "temp_target", what=what, t=round(t), g=round(g))
        return _t(lang, "temp", what=what, t=round(t))

    parts: list[str | None] = []
    if heater in (None, "bed"):
        parts.append(say(_t(lang, "bed"), m.get("bed_temperature"), m.get("bed_target")))
    if heater in (None, "chamber"):
        ch = data.chamber or {}
        text = say(_t(lang, "chamber"), ch.get("temperature"), ch.get("target")) or say(
            _t(lang, "chamber"), m.get("cavity_temp"), None)
        if text is None and heater == "chamber":
            return _t(lang, "no_chamber")
        parts.append(text)
    if heater in (None, "nozzle"):
        for i, key in enumerate(("extruder", "extruder1", "extruder2", "extruder3")):
            t, g = m.get(f"{key}_temperature"), m.get(f"{key}_target")
            # without a choice only the heads that do something (not four times room temperature)
            if heater is None and not ((isinstance(g, (int, float)) and g > 0) or (isinstance(t, (int, float)) and t >= 50)):
                continue
            parts.append(say(_t(lang, "nozzle", n=i + 1), t, g))
    texts = [p for p in parts if p]
    return (". ".join(texts) + ".") if texts else _t(lang, "no_temp")


def _coordinators(hass: HomeAssistant) -> list[Any]:
    return [e.runtime_data for e in hass.config_entries.async_loaded_entries(DOMAIN)]


class _Base(intent.IntentHandler):
    """Common intent handling: language, all printers, one spoken answer."""
    platforms = None

    def __init__(self, intent_type: str) -> None:
        self.intent_type = intent_type

    async def async_handle(self, intent_obj: intent.Intent) -> intent.IntentResponse:
        """Run the handler for every configured printer and join the answers."""
        hass = intent_obj.hass
        lang = lang_of(intent_obj.language or hass.config.language)
        response = intent_obj.create_response()
        coords = _coordinators(hass)
        if not coords:
            response.async_set_speech(_t(lang, "none"))
            return response
        slots = {k: v.get("value") for k, v in (intent_obj.slots or {}).items()}
        several = len(coords) > 1
        texts = []
        for c in coords:
            text = await self.handle(c, lang, slots)
            # 2.5: with several printers each answer says which printer it is
            texts.append(f"{naming.device_name(hass, c.config_entry)}: {text}" if several else text)
        response.async_set_speech(" ".join(texts))
        return response

    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        raise NotImplementedError


class StatusIntent(_Base):
    """How far is the printer?"""
    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        return status_speech(coord, lang)


class FilamentIntent(_Base):
    """Which filament is in head N (or in all heads)?"""

    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        head = slots.get("head")
        try:
            head = int(head) if head is not None else None
        except (TypeError, ValueError):
            head = None
        return filament_speech(coord, lang, head)


class QueueIntent(_Base):
    """What is in the queue?"""
    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        return queue_speech(coord, lang)


class MaintenanceIntent(_Base):
    """Is maintenance due?"""
    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        return await maintenance_speech(coord, lang)


class TemperatureIntent(_Base):
    """How hot is the bed / chamber / nozzle?"""
    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        heater = slots.get("heater")
        return temperature_speech(coord, lang, heater if heater in ("bed", "chamber", "nozzle") else None)


class ActionIntent(_Base):
    """Pause or resume the print."""
    def __init__(self, intent_type: str, action: str, need: str) -> None:
        super().__init__(intent_type)
        self.action, self.need = action, need

    async def handle(self, coord: Any, lang: str, slots: dict[str, Any]) -> str:
        """Execute the action if the print state allows it."""
        state = coord.current_print_state()
        if state != self.need:
            # Pause/resume takes a few seconds on the printer (parking or approaching the head)
            if self.action == "pause" and state == "paused":
                return _t(lang, "already_paused")
            if self.action == "resume" and state == "printing":
                return _t(lang, "already_running")
            return _t(lang, "nothing" if self.action == "pause" else "not_paused")
        try:
            await coord.client.print_action(self.action)
        except MoonrakerError as err:
            _LOGGER.warning("Voice command %s failed: %s", self.action, err)
            return _t(lang, "no_reaction")
        await coord.async_request_refresh()
        return _t(lang, "pausing" if self.action == "pause" else "resuming")


# SHA-256 of every version of the sentence files shipped so far, per language; add the
# new hash when SENTENCES changes (a test checks that the current texts are listed).
SHIPPED_SENTENCES = {
    "de": {"9e13cb83be91c5d81ca458b7c6c39ae56cedaa8e472a7d7d72f324cf5c61852f",
           "00f1f9f7493e3393eddf93c34a0b68545058d0e3fd43037cd666891826d249bb",
           "e848c5ab4f8c063737db7341b93fd3e9b779ec22c88c8504a7a26aacf5f50318"},  # 2.5.0b1
    "en": {"8c47103f10d5bc2a1721deefaed8c108d8caf3f0879f3f8342952aa9d9d7df84",
           "b164724e5ca323efeb15bd84f3ddea3a41538baa4ad88c1379b40d3c0c33c465",
           "81cf4ebb52b4e294cda3afc514a603907bc465572138cdc7f0a8a5656dfa86c4"},  # 2.5.0b1
    # 2.5.0b1: first version in these languages
    "es": {"1d12b5b83220d2b9bdbd0625e2a3756a0c4afc31c3324b8b744b6639c5dbb9b0"},
    "fr": {"89fad7dd13e2a45f81da65b662d2fb1aa42f4ecfecb80ad351a95ae54cf5f619"},
    "it": {"ac8fd62d51cd2bac10cb40634cb6639514b34e2e93f3c6cc30be4091df674342"},
    "nl": {"fb590c5eb08576880570dd68dc660926902c103517631ef1d1ec6c24d07ea6d2"},
    "pt": {"300f441c6ace7feb99a217b40e9a427eacc58fb371a91b2afedc37379dab5283"},
    "tr": {"2cc96631cbc0643eb4ada3cd4c70eddf94708134455c42e24b6a9f4528a3fe03"},
    "zh-CN": {"507cccc53d95145350d8575364461dac364f4310d01b4003accf8b34144eb301"},  # 2.7.1
}


def _write_sentences(config_dir: str) -> bool:
    """Write missing sentence files, replace untouched earlier versions (blocking)."""
    changed = False
    for lang, text in SENTENCES.items():
        target = Path(config_dir) / "custom_sentences" / lang / FILENAME
        if target.exists():
            current = target.read_text(encoding="utf-8")
            digest = hashlib.sha256(current.encode("utf-8")).hexdigest()
            if current == text or digest not in SHIPPED_SENTENCES.get(lang, set()):
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        changed = True
    return changed


async def async_setup_voice(hass: HomeAssistant) -> None:
    """Register the intents and the Assist sentences."""
    intent.async_register(hass, StatusIntent(INTENT_STATUS))
    intent.async_register(hass, ActionIntent(INTENT_PAUSE, "pause", "printing"))
    intent.async_register(hass, ActionIntent(INTENT_RESUME, "resume", "paused"))
    intent.async_register(hass, FilamentIntent(INTENT_FILAMENT))
    intent.async_register(hass, QueueIntent(INTENT_QUEUE))
    intent.async_register(hass, MaintenanceIntent(INTENT_MAINTENANCE))
    intent.async_register(hass, TemperatureIntent(INTENT_TEMPERATURE))
    try:
        changed = await hass.async_add_executor_job(_write_sentences, hass.config.config_dir)
    except OSError as err:
        _LOGGER.warning("Assist sentences not written: %s", err)
        return
    if changed and hass.services.has_service("conversation", "reload"):
        await hass.services.async_call("conversation", "reload", {}, blocking=False)
