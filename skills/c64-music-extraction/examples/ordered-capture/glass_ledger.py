"""Turn only the bundled Glass Steps write log into an editable voice ledger."""
import json
import math
from fractions import Fraction
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from trace_states import _read_writes, interpret

CLOCK = 1022727
CALLS_PER_SECOND = Fraction(CLOCK, 17095)  # Modeled NTSC VBI, not measured.


def us(call):
    return round(call * 1_000_000 / CALLS_PER_SECOND)


def glass_ledger(writes):
    trace = interpret('sid', writes, clock_hz=CLOCK, tick_hz=CALLS_PER_SECOND, end_tick=119)
    rows = trace['intervals']
    # This player writes one pitch per attack, with no pitch updates in a hold.
    # A different ordering could have the same latches at the end of every call.
    if len(rows) != 16:
        raise ValueError('expected eight attack and release pairs')
    voices = [dict(name=f'SID 1 voice {n}', channel=n, notes=[]) for n in (1, 2, 3)]
    for on, off in zip(rows[::2], rows[1::2]):
        attack = on['start_tick']
        gate = len(on['writes']) - 1
        if (on['gate_edges'] != [dict(write_index=gate, voice=1, gate=True)]
                or [a for a, v in on['writes'][-3:]] != [0xd400, 0xd401, 0xd404]
                or off['gate_edges'] != [dict(write_index=0, voice=1, gate=False)]
                or off['start_tick'] != attack + 11):
            raise ValueError('expected pitch before gate and an 11-call hold')
        hz = on['voices'][0]['oscillator_hz']
        key = round(69 + 12 * math.log2(hz / 440))
        voices[0]['notes'].append(dict(start_us=us(attack), end_us=us(off['start_tick']),
                                       key=key, curve=[dict(us=us(attack), hz=hz)]))
    return dict(end_us=us(trace['end_tick']), bend_range=2, voices=voices)


if __name__ == '__main__':
    with (HERE / 'glass-steps-writes.csv').open(newline='') as source:
        print(json.dumps(glass_ledger(_read_writes(source)), indent=2))
