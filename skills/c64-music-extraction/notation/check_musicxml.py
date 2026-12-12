"""Independently read this monophonic MusicXML profile and check a gate oracle.

This checker does not import the exporter or its rhythmic/pitch tables.  It is
not a general MusicXML importer, an XSD validator, or a Sibelius UI test.
"""
import argparse
import csv
from fractions import Fraction
from pathlib import Path
import xml.etree.ElementTree as ET


NOTE_LENGTHS = {'whole': 32, 'half': 16, 'quarter': 8, 'eighth': 4,
                '16th': 2, '32nd': 1}
STEPS = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_score(path):
    root = ET.parse(path).getroot()
    require(root.tag == 'score-partwise' and root.get('version') == '4.0', 'expected score-partwise 4.0')
    declarations = root.findall('part-list/score-part')
    parts = root.findall('part')
    ids = [p.get('id') for p in declarations]
    require(ids and len(set(ids)) == len(ids) and ids == [p.get('id') for p in parts], 'part identity mismatch')
    result = []
    for declaration, part in zip(declarations, parts):
        gates, rests, marks, tempos, lengths, meters, partial = [], [], [], [], [], [], []
        instrument_ids = [i.get('id') for i in declaration.findall('score-instrument')]
        divisions = meter = clef = None
        pos = 0
        held = None
        for measure in part.findall('measure'):
            start = pos
            attributes = measure.find('attributes')
            if attributes is not None:
                require(attributes.find('transpose') is None, 'unexpected pitch transposition')
                if attributes.find('divisions') is not None:
                    divisions = int(attributes.findtext('divisions'))
                    require(divisions > 0, 'nonpositive divisions')
                if attributes.find('time') is not None:
                    time = attributes.find('time')
                    meter = (int(time.findtext('beats')), int(time.findtext('beat-type')))
                    require(min(meter) > 0, 'nonpositive meter')
                if attributes.find('clef') is not None:
                    c = attributes.find('clef')
                    clef = (c.findtext('sign'), c.findtext('line'), c.findtext('clef-octave-change', '0'))
            require(divisions and meter and clef, 'missing initial attributes')
            for item in measure:
                if item.tag == 'direction':
                    for sound in item.findall('sound'):
                        if sound.get('tempo'):
                            tempo = Fraction(sound.get('tempo'))
                            require(tempo > 0, 'nonpositive quarter tempo')
                            require(item.findtext('direction-type/metronome/beat-unit') == 'quarter'
                                    and Fraction(item.findtext('direction-type/metronome/per-minute')) == tempo,
                                    'printed/playback tempo mismatch')
                            tempos.append((pos, tempo))
                    for word in item.findall('direction-type/words'):
                        marks.append((pos, word.text))
                elif item.tag == 'note':
                    require(item.find('chord') is None, 'unexpected polyphony')
                    if item.findtext('notehead') == 'x':
                        require(item.find('accidental') is None, 'accidental on an X-head')
                    duration = Fraction(int(item.findtext('duration'))*8, divisions)
                    require(duration > 0 and duration.denominator == 1, 'non-grid duration')
                    duration = int(duration)
                    rest = item.find('rest')
                    if rest is None or rest.get('measure') != 'yes':
                        value = NOTE_LENGTHS[item.findtext('type')]
                        dots = len(item.findall('dot'))
                        require(dots <= 1 and duration == Fraction(value)*(Fraction(3, 2) if dots else 1),
                                'duration/type mismatch')
                    else:
                        require(pos == start and len(measure.findall('note')) == 1, 'invalid whole-measure rest')
                    ties = [t.get('type') for t in item.findall('tie')]
                    drawn = [t.get('type') for t in item.findall('notations/tied')]
                    require(ties == drawn and len(set(ties)) == len(ties)
                            and set(ties) <= {'start', 'stop'}, 'sound/notation tie mismatch')
                    if rest is not None:
                        require(not ties and held is None and item.find('pitch') is None
                                and item.find('unpitched') is None, 'rest interrupts held note')
                        if rests and rests[-1][1] == pos:
                            rests[-1] = (rests[-1][0], pos+duration)
                        else:
                            rests.append((pos, pos+duration))
                    else:
                        pitch = item.find('pitch')
                        if pitch is not None:
                            require(item.find('unpitched') is None, 'pitched and unpitched note')
                            key = (int(pitch.findtext('octave'))+1)*12 + STEPS[pitch.findtext('step')] + int(pitch.findtext('alter', '0'))
                        else:
                            require(item.find('unpitched') is not None and item.findtext('notehead') == 'x', 'missing percussion proxy')
                            references = item.findall('instrument')
                            require(len(references) == 1, 'missing or ambiguous percussion instrument reference')
                            instrument_id = references[0].get('id')
                            require(instrument_id and instrument_ids.count(instrument_id) == 1,
                                    'missing or ambiguous percussion instrument declaration')
                            instruments = [m for m in declaration.findall('midi-instrument') if m.get('id') == instrument_id]
                            require(len(instruments) == 1 and instruments[0].findtext('midi-channel') == '10', 'missing percussion mapping')
                            key = int(instruments[0].findtext('midi-unpitched'))-1
                        require(0 <= key <= 127, 'out-of-range pitch')
                        if 'stop' in ties:
                            require(held is not None and held[1] == key, 'orphan/mismatched tie stop')
                        else:
                            require(held is None, 'missing tie stop')
                            held = (pos, key)
                        if 'start' not in ties:
                            gates.append((held[0], pos+duration, key))
                            held = None
                    pos += duration
                else:
                    require(item.tag in ('attributes', 'print', 'barline'), 'unsupported measure content')
            length = pos-start
            capacity = Fraction(meter[0]*32, meter[1])
            short = measure.get('implicit') == 'yes'
            require(0 < length <= capacity and (short or length == capacity), 'measure duration/meter mismatch')
            lengths.append(length)
            meters.append(meter)
            partial.append(short)
        require(held is None, 'unterminated tie')
        result.append(dict(label=declaration.findtext('part-name'), short=declaration.findtext('part-abbreviation'),
                           clef=clef, gates=gates, rests=rests, marks=marks, tempos=tempos,
                           bars=lengths, meters=meters, partial=partial))
    return root, result


def verify(path, expected_csv, bars):
    _, parts = read_score(path)
    with open(expected_csv, newline='') as f:
        expected = sorted(tuple(int(row[k]) for k in ('staff', 'start_32nd', 'end_32nd', 'key'))
                          for row in csv.DictReader(f))
    expected_staves = {staff for staff, _, _, _ in expected}
    require(expected_staves == set(range(1, len(parts)+1)),
            f'staff mismatch: expected {sorted(expected_staves)}, MusicXML has {len(parts)} parts')
    actual = sorted((staff, a, b, k) for staff, part in enumerate(parts, 1) for a, b, k in part['gates'])
    require(actual == expected, f'gate mismatch: expected {expected}, MusicXML {actual}')
    for staff, part in enumerate(parts, 1):
        require(part['bars'] == bars, 'wrong measure lengths or silent tail')
        gaps, end = [], 0
        for lane, a, b, _ in expected:
            if lane != staff:
                continue
            if a > end:
                gaps.append((end, a))
            end = b
        if end < sum(bars):
            gaps.append((end, sum(bars)))
        require(part['rests'] == gaps, 'rest mismatch')
    print(f'PASS: {len(actual)} MusicXML gates across {len(parts)} parts; measures and rests match')
    return parts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('musicxml', type=Path)
    parser.add_argument('expected_csv', type=Path)
    parser.add_argument('bars_32nds', type=int, nargs='+')
    args = parser.parse_args()
    verify(args.musicxml, args.expected_csv, args.bars_32nds)
