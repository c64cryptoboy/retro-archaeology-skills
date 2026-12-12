"""Write uncompressed MusicXML from the reading score's shared bar segments."""
from decimal import Decimal, localcontext
from fractions import Fraction
import xml.etree.ElementTree as ET


TYPES = {'1': 'whole', '2': 'half', '4': 'quarter', '8': 'eighth',
         '16': '16th', '32': '32nd'}
# Use the same sharp spelling as the LilyPond writer, not a key detector.
PITCHES = [('C', 0), ('C', 1), ('D', 0), ('D', 1), ('E', 0), ('F', 0),
           ('F', 1), ('G', 0), ('G', 1), ('A', 0), ('A', 1), ('B', 0)]


def element(parent, tag, text=None, **attrs):
    node = ET.SubElement(parent, tag, attrs)
    if text is not None:
        node.text = str(text)
    return node


def measure_meters(plan):
    """An explicit nominal meter permits short bars; otherwise show actual lengths."""
    bars = plan['bars_32nds']
    meter = plan.get('time_signature')
    if meter is not None:
        if (not isinstance(meter, list) or len(meter) != 2
                or any(type(n) is not int for n in meter)
                or meter[0] < 1 or meter[1] not in (1, 2, 4, 8, 16, 32)):
            raise ValueError('time_signature must be [positive beats, power-of-two denominator through 32]')
        capacity = Fraction(32*meter[0], meter[1])
        if any(length > capacity for length in bars):
            raise ValueError('a bar exceeds the supplied time_signature')
        return [(tuple(meter), length < capacity) for length in bars]
    # This is only an exact capacity label, not a guess at musical grouping.
    return [(next((length*den//32, den) for den in (4, 8, 16, 32)
                  if length*den % 32 == 0), False) for length in bars]


def write_musicxml(path, plan, score, bpm):
    meters = measure_meters(plan)
    with localcontext() as context:
        # libxml2's XSD decimal validator accepts at most 24 significant digits.
        context.prec = 24
        tempo = format(Decimal(bpm.numerator)/Decimal(bpm.denominator), 'f')
    root = ET.Element('score-partwise', version='4.0')
    element(element(root, 'work'), 'work-title', plan['title'])
    if plan['subtitle']:
        element(root, 'movement-title', plan['subtitle'])
    for kind, text in [('title', plan['title']), ('subtitle', plan['subtitle'])]:
        if text:
            credit = element(root, 'credit')
            element(credit, 'credit-type', kind)
            element(credit, 'credit-words', text)
    parts = element(root, 'part-list')
    for index, (spec, _) in enumerate(score, 1):
        part_id = f'P{index}'
        part = element(parts, 'score-part', id=part_id)
        element(part, 'part-name', spec['label'])
        element(part, 'part-abbreviation', spec['short'])
        if spec.get('drum'):
            instrument = element(part, 'score-instrument', id=part_id+'-I1')
            element(instrument, 'instrument-name', 'Snare proxy')
            midi = element(part, 'midi-instrument', id=part_id+'-I1')
            element(midi, 'midi-channel', 10)
            element(midi, 'midi-unpitched', 39)  # MusicXML is 1-based; GM/MIDI key 38.
    for index, (spec, measures) in enumerate(score, 1):
        part_id = f'P{index}'
        part = element(root, 'part', id=part_id)
        drum = bool(spec.get('drum'))
        for bar, segments in enumerate(measures):
            meter, short = meters[bar]
            measure = element(part, 'measure', number=str(bar+1), **({'implicit': 'yes'} if short else {}))
            if bar and bar in plan.get('page_turn_after', []):
                element(measure, 'print', **{'new-page': 'yes'})
            if not bar or meter != meters[bar-1][0]:
                attributes = element(measure, 'attributes')
                if not bar:
                    element(attributes, 'divisions', 8)  # One duration unit = one written 32nd.
                time = element(attributes, 'time')
                element(time, 'beats', meter[0])
                element(time, 'beat-type', meter[1])
                if not bar:
                    clef = element(attributes, 'clef')
                    name = spec.get('clef', 'treble')
                    element(clef, 'sign', 'percussion' if drum else ('F' if name == 'bass' else 'G'))
                    if not drum:
                        element(clef, 'line', 4 if name == 'bass' else 2)
                        if name == 'treble_8':
                            element(clef, 'clef-octave-change', -1)
                    else:
                        element(element(attributes, 'staff-details'), 'staff-lines', 1)
            if not bar and index == 1:
                direction = element(measure, 'direction', placement='above')
                metronome = element(element(direction, 'direction-type'), 'metronome')
                element(metronome, 'beat-unit', 'quarter')
                element(metronome, 'per-minute', tempo)
                element(direction, 'sound', tempo=tempo)
                if plan.get('legend'):
                    element(element(element(measure, 'direction', placement='above'),
                                    'direction-type'), 'words', plan['legend'])
            for s in segments:
                if s.mark:
                    direction = element(measure, 'direction', placement='above')
                    element(element(direction, 'direction-type'), 'words', s.mark)
                note = element(measure, 'note')
                if s.key is None:
                    element(note, 'rest', **({'measure': 'yes'} if s.whole_rest else {}))
                elif drum:
                    unpitched = element(note, 'unpitched')
                    element(unpitched, 'display-step', 'B')
                    element(unpitched, 'display-octave', 4)
                else:
                    if not 12 <= s.key <= 127:
                        raise ValueError('MusicXML pitched notes require MIDI keys 12 through 127 (octaves 0 through 9)')
                    pitch = element(note, 'pitch')
                    step, alter = PITCHES[s.key % 12]
                    element(pitch, 'step', step)
                    if alter:
                        element(pitch, 'alter', alter)
                    # MusicXML pitch is sounding pitch even under an octave clef.
                    # Do not also emit <transpose>, which would shift playback.
                    element(pitch, 'octave', s.key//12-1)
                element(note, 'duration', s.units)
                ties = [kind for kind, present in [('stop', s.tie_stop), ('start', s.tie_start)] if present]
                for kind in ties:
                    element(note, 'tie', type=kind)
                if drum and s.key is not None:
                    element(note, 'instrument', id=part_id+'-I1')
                if not s.whole_rest:
                    element(note, 'type', TYPES[s.value.rstrip('.')])
                    if s.value.endswith('.'):
                        element(note, 'dot')
                if drum and s.key is not None:
                    element(note, 'notehead', 'x')
                if ties:
                    notations = element(note, 'notations')
                    for kind in ties:
                        element(notations, 'tied', type=kind)
            if bar == len(measures)-1:
                element(element(measure, 'barline', location='right'), 'bar-style', 'light-heavy')
    wire = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    path.write_bytes(wire + b'\n')
