"""MusicXML roundtrips and corruptions, using only the original authored fixture."""
import copy
import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

import mido

from check_musicxml import verify
from midi_score import engrave


FIX = Path(__file__).resolve().parent/'fixture'


class MusicXMLTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.plan = json.loads((FIX/'plan.json').read_text())
        self.midi = FIX/'performance.mid'
        self.oracle = FIX/'expected.csv'

    def export(self):
        plan = self.out/'plan.json'
        plan.write_text(json.dumps(self.plan))
        engrave(self.midi, plan, self.out)
        self.xml = self.out/'score.musicxml'
        return verify(self.xml, self.oracle, self.plan['bars_32nds'])

    def assert_corruption_rejected(self, root, message):
        wrong = self.out/'wrong.musicxml'
        ET.ElementTree(root).write(wrong, encoding='utf-8', xml_declaration=True)
        with self.assertRaisesRegex(ValueError, message):
            verify(wrong, self.oracle, self.plan['bars_32nds'])

    def test_import_from_skill_root(self):
        self.export()
        target = self.out/'package'
        subprocess.run([
            sys.executable, '-B', '-c',
            'from notation.midi_score import engrave; import sys; engrave(*sys.argv[1:])',
            self.midi, self.out/'plan.json', target,
        ], cwd=FIX.parents[1], check=True)
        for name in ('gates.csv', 'score.ly', 'score.musicxml'):
            self.assertEqual((target/name).read_bytes(), (self.out/name).read_bytes(), name)

    def test_authored_roundtrip(self):
        parts = self.export()
        root = ET.parse(self.xml).getroot()
        self.assertEqual(root.findtext('work/work-title'), self.plan['title'])
        self.assertEqual(root.findtext('movement-title'), self.plan['subtitle'])
        self.assertEqual([(p['label'], p['short'], p['clef']) for p in parts],
                         [('Reed', 'R', ('G', '2', '0')), ('Low', 'L', ('F', '4', '0'))])
        self.assertEqual([p['meters'] for p in parts], [[(4, 4), (4, 4)]]*2)
        self.assertEqual(parts[0]['tempos'], [(0, Fraction(100))])
        self.assertEqual(parts[1]['tempos'], [])
        self.assertEqual(parts[0]['marks'], [(0, '* = moving pitch bend'), (24, '*')])
        # Explicitly retain both adjacent attacks and all leading/trailing silence.
        self.assertEqual(parts[0]['gates'][:2], [(0, 8, 60), (8, 16, 60)])
        self.assertEqual(parts[0]['rests'], [(16, 24), (40, 44), (52, 64)])
        self.assertEqual(parts[1]['rests'], [(0, 4), (20, 36), (48, 64)])
        self.assertEqual(len(root.findall('.//tie[@type="start"]')), 4)
        self.assertEqual(len(root.findall('.//tie[@type="stop"]')), 4)

    def test_pickup_octave_clef_rational_tempo_and_escaping(self):
        self.plan.update(bars_32nds=[8, 32, 24], time_signature=[4, 4], quarter_bpm='140/3',
                         title='Study <one> & "two"', subtitle='Éditable')
        self.plan['voices'][0].update(clef='treble_8', label='Reed & <echo>', short='R&')
        parts = self.export()
        self.assertEqual(parts[0]['clef'], ('G', '2', '-1'))
        self.assertEqual(parts[0]['gates'][0][2], 60)  # Not 48 or 72 under the octave clef.
        self.assertEqual(parts[0]['label'], 'Reed & <echo>')
        self.assertEqual(parts[0]['partial'], [True, False, True])
        self.assertEqual(parts[0]['meters'], [(4, 4)]*3)
        self.assertLess(abs(parts[0]['tempos'][0][1]-Fraction(140, 3)), Fraction(1, 10**20))
        decimal_bpm = ET.parse(self.xml).find('.//sound').get('tempo')
        self.assertLessEqual(len(decimal_bpm.replace('.', '')), 24)  # libxml2 decimal validation.
        self.assertEqual(ET.parse(self.xml).findtext('work/work-title'), self.plan['title'])
        self.assertIsNone(ET.parse(self.xml).find('.//transpose'))

    def test_changing_measure_capacities(self):
        self.plan['bars_32nds'] = [24, 40]
        parts = self.export()
        self.assertEqual(parts[0]['meters'], [(3, 4), (5, 4)])

    def test_all_rest_final_measure(self):
        self.plan['bars_32nds'] = [32, 20, 12]
        self.export()
        root = ET.parse(self.xml).getroot()
        for part in root.findall('part'):
            final = part.findall('measure')[-1]
            self.assertEqual(len(final.findall('note')), 1)
            self.assertEqual(final.find('note/rest').get('measure'), 'yes')
            self.assertEqual(final.findtext('note/duration'), '12')

    def test_extra_silent_staff(self):
        self.export()
        root = ET.parse(self.xml).getroot()
        declaration = ET.SubElement(root.find('part-list'), 'score-part', id='P3')
        ET.SubElement(declaration, 'part-name').text = 'Silent'
        part = ET.SubElement(root, 'part', id='P3')
        for number, length in enumerate(self.plan['bars_32nds'], 1):
            measure = ET.SubElement(part, 'measure', number=str(number))
            if number == 1:
                measure.append(copy.deepcopy(root.find('part/measure/attributes')))
            note = ET.SubElement(measure, 'note')
            ET.SubElement(note, 'rest', measure='yes')
            ET.SubElement(note, 'duration').text = str(length)
        self.assert_corruption_rejected(root, 'staff mismatch')

    def test_sharps_and_pitch_range(self):
        mapping = {60: 61, 67: 12, 69: 127, 48: 49, 53: 54}
        smf = mido.MidiFile(self.midi)
        for track in smf.tracks:
            for msg in track:
                if msg.type in ('note_on', 'note_off'):
                    msg.note = mapping[msg.note]
        self.midi = self.out/'pitches.mid'
        smf.save(self.midi)
        with self.oracle.open(newline='') as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            row['key'] = mapping[int(row['key'])]
        self.oracle = self.out/'pitches.csv'
        with self.oracle.open('w', newline='') as f:
            writer = csv.DictWriter(f, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        self.export()
        pitches = ET.parse(self.xml).findall('.//pitch')
        self.assertTrue(any(p.findtext('alter') == '1' for p in pitches))
        self.assertTrue(any(p.findtext('octave') == '0' for p in pitches))
        self.assertTrue(any(p.findtext('octave') == '9' for p in pitches))

    def test_refuse_unrepresentable_octave_without_transposition(self):
        smf = mido.MidiFile(self.midi)
        for msg in smf.tracks[1]:
            if msg.type in ('note_on', 'note_off'):
                msg.note = 0
        self.midi = self.out/'too-low.mid'
        smf.save(self.midi)
        with self.assertRaisesRegex(ValueError, 'MusicXML pitched notes require MIDI keys 12 through 127'):
            self.export()
        self.assertFalse((self.out/'score.musicxml').exists())

    def test_snare_proxy(self):
        smf = mido.MidiFile(self.midi)
        for msg in smf.tracks[2]:
            if hasattr(msg, 'channel'):
                msg.channel = 9
            if msg.type in ('note_on', 'note_off'):
                msg.note = 38
        self.midi = self.out/'proxy.mid'
        smf.save(self.midi)
        with self.oracle.open(newline='') as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            if row['staff'] == '2':
                row['key'] = '38'
        self.oracle = self.out/'proxy.csv'
        with self.oracle.open('w', newline='') as f:
            writer = csv.DictWriter(f, rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        self.plan['voices'][1]['drum'] = 'sn'
        parts = self.export()
        self.assertEqual(parts[1]['clef'], ('percussion', None, '0'))
        root = ET.parse(self.xml).getroot()
        for note in root.findall('part')[1].findall('measure/note'):
            if note.find('rest') is None:
                self.assertIsNone(note.find('pitch'))
                self.assertIsNotNone(note.find('unpitched'))
                self.assertEqual(note.findtext('notehead'), 'x')
        self.assertEqual(root.findtext('part-list/score-part/midi-instrument/midi-unpitched'), '39')
        for sign, attrs in [('natural', {}), ('flat', {'parentheses': 'yes'})]:
            wrong = copy.deepcopy(root)
            cross = next(n for n in wrong.findall('.//note') if n.findtext('notehead') == 'x')
            cross.insert(list(cross).index(cross.find('notehead')), ET.Element('accidental', attrs))
            cross.find('accidental').text = sign
            self.assert_corruption_rejected(wrong, 'accidental on an X-head')
        for corruption in ('renamed', 'duplicate'):
            with self.subTest(declaration=corruption):
                wrong = copy.deepcopy(root)
                part = wrong.findall('part-list/score-part')[1]
                instrument = part.find('score-instrument')
                if corruption == 'renamed':
                    instrument.set('id', 'other')
                else:
                    part.insert(list(part).index(instrument), copy.deepcopy(instrument))
                self.assert_corruption_rejected(wrong, 'percussion instrument declaration')
        # A second declared instrument is harmless until the same note selects both.
        extra = copy.deepcopy(root)
        part = extra.findall('part-list/score-part')[1]
        drum = ET.Element('score-instrument', id='kick')
        ET.SubElement(drum, 'instrument-name').text = 'Kick'
        part.insert(list(part).index(part.find('midi-instrument')), drum)
        mapping = ET.SubElement(part, 'midi-instrument', id='kick')
        ET.SubElement(mapping, 'midi-channel').text = '10'
        ET.SubElement(mapping, 'midi-unpitched').text = '37'
        ET.ElementTree(extra).write(self.xml, encoding='utf-8', xml_declaration=True)
        verify(self.xml, self.oracle, self.plan['bars_32nds'])
        for offset, order in enumerate(('kick first', 'snare first')):
            with self.subTest(order=order):
                wrong = copy.deepcopy(extra)
                note = wrong.find('.//note[instrument]')
                index = list(note).index(note.find('instrument'))
                note.insert(index + offset, ET.Element('instrument', id='kick'))
                self.assert_corruption_rejected(wrong, 'percussion instrument reference')
        # A wrong GM mapping still parses as MusicXML, but must fail the gate oracle.
        root.find('part-list/score-part/midi-instrument/midi-unpitched').text = '38'
        self.assert_corruption_rejected(root, 'gate mismatch')

    def test_duration_negative_still_fills_bar(self):
        self.export()
        root = ET.parse(self.xml).getroot()
        measure = root.find('part/measure')
        note = measure.find('note')
        note.find('duration').text = '4'
        note.find('type').text = 'eighth'
        rest = ET.Element('note')
        ET.SubElement(rest, 'rest')
        ET.SubElement(rest, 'duration').text = '4'
        ET.SubElement(rest, 'type').text = 'eighth'
        measure.insert(list(measure).index(note)+1, rest)
        self.assert_corruption_rejected(root, 'gate mismatch')

    def test_tie_and_reattack_negatives(self):
        self.export()
        base = ET.parse(self.xml).getroot()
        root = copy.deepcopy(base)
        # Both sounding and visual ties are needed for a held gate.
        note = next(n for n in root.findall('.//note') if n.find('tie') is not None)
        note.remove(note.find('tie'))
        self.assert_corruption_rejected(root, 'sound/notation tie mismatch')
        root = copy.deepcopy(base)
        # Wrongly join two adjacent Cs.  Durations, pitches, and bar sums still agree.
        first, second = root.find('part/measure').findall('note')[:2]
        for note, kind in [(first, 'start'), (second, 'stop')]:
            ET.SubElement(note, 'tie', type=kind)
            ET.SubElement(ET.SubElement(note, 'notations'), 'tied', type=kind)
        self.assert_corruption_rejected(root, 'gate mismatch')
        root = copy.deepcopy(base)
        # Removing both sides of a barline tie turns one gate into two attacks.
        for note in root.find('part').findall('measure/note'):
            if note.findtext('pitch/step') == 'G':
                for tag in ('tie', 'notations'):
                    for child in note.findall(tag):
                        note.remove(child)
        self.assert_corruption_rejected(root, 'gate mismatch')

    def test_structural_negatives(self):
        self.export()
        base = ET.parse(self.xml).getroot()
        for description in ('duration/type', 'bar length', 'tempo', 'part identity', 'octave'):
            with self.subTest(description=description):
                root = copy.deepcopy(base)
                if description == 'duration/type':
                    root.find('part/measure/note/type').text = 'half'
                elif description == 'bar length':
                    last = root.find('part').findall('measure')[-1]
                    last.remove(last.findall('note')[-1])
                elif description == 'tempo':
                    root.find('.//sound').set('tempo', '99')
                elif description == 'part identity':
                    root.find('part').set('id', 'missing')
                else:
                    root.find('.//pitch/octave').text = '3'
                self.assert_corruption_rejected(root, 'mismatch')

    def test_refuse_invalid_meter_and_proxy(self):
        for meter in ([4, 3], [0, 4], [4.0, 4], [3, 4]):
            with self.subTest(meter=meter):
                self.plan['time_signature'] = meter
                with self.assertRaisesRegex(ValueError, 'time_signature'):
                    self.export()
                self.assertFalse((self.out/'score.musicxml').exists())
        del self.plan['time_signature']
        self.plan['voices'][0]['drum'] = 'sn'
        with self.assertRaisesRegex(ValueError, 'snare proxy requires GM key 38'):
            self.export()


if __name__ == '__main__':
    unittest.main()
