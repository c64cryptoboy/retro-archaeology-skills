"""Check the authored return and pointer examples with the public shared/6502 helper."""
import unittest

from cpu6502 import Cpu6502Emulator, FC, FD, FN, FU, FV, FZ


CALLER, CALLEE = 0x4700, 0x4800
CALLER_S = 0xD4
CODE = bytes.fromhex("8A 48 A2 3C B0 03 68 AA 60 68 AA 60")
# At $480A only: TSX instead of TAX.  Both instructions write X.
ALTERED = CODE[:10] + b"\xBA" + CODE[11:]


def observe(code, x, carry):
    cpu = Cpu6502Emulator()
    cpu.memory[CALLER:CALLER + 3] = bytes.fromhex("20 00 48")  # JSR $4800
    cpu.memory[CALLEE:CALLEE + len(code)] = code
    cpu.pc, cpu.sp, cpu.x = CALLER, CALLER_S, x
    if carry:
        cpu.flags |= FC
    cpu.runcpu()  # execute the call
    if cpu.pc != CALLEE:
        raise AssertionError("caller did not reach the callee")
    entry_s = cpu.sp
    for _ in range(7):
        pc, before_s = cpu.pc, cpu.sp
        if not CALLEE <= pc < CALLEE + len(code):
            raise AssertionError(f"left callee at ${pc:04X} without RTS")
        cpu.runcpu()
        if pc in (0x4808, 0x480B):
            return pc, entry_s, before_s, cpu.pc, cpu.sp, cpu.a, cpu.x
    raise AssertionError("no return within seven callee instructions")


class ReturnsTest(unittest.TestCase):
    def check_variant(self, code, altered):
        for carry in (0, 1):
            for x in range(256):
                with self.subTest(carry=carry, x=x):
                    # Independent oracle: RTS site, S at entry/RTS, resumed PC/S, A, X.
                    want_x = 0xD2 if altered and carry else x
                    self.assertEqual(observe(code, x, carry),
                                     (0x480B if carry else 0x4808, 0xD2, 0xD2,
                                      0x4703, 0xD4, x, want_x))

    def test_both_returns_restore_x(self):
        self.check_variant(CODE, False)

    def test_changed_arm_balances_stack_but_uses_wrong_source(self):
        self.check_variant(ALTERED, True)


class PointerStepTest(unittest.TestCase):
    def run_block(self, initial, flags):
        # $8000: LDA $10; CLC; ADC #$28; STA $10; BCC $800B; INC $11
        code = bytes.fromhex("A5 10 18 69 28 85 10 90 02 E6 11")
        cpu = Cpu6502Emulator()
        cpu.inject_bytes(0x8000, code)
        cpu.set_le_word(0x10, initial)
        cpu.init_cpu(0x8000, newx=0x12, newy=0x34, flags=FU | flags)
        for _ in range(6):
            cpu.runcpu()
            if cpu.pc == 0x800B:  # no_carry: join, not a return instruction
                return cpu
        self.fail("pointer block did not reach the join within six instructions")

    def test_binary_pointer_and_flags(self):
        # Expected N/Z come from the low byte until carry selects the high byte.
        cases = (
            (0x2009, 0),
            (0x2058, FN | FV),  # $58 + $28 = $80: signed overflow, no carry
            (0x20D7, FN),       # last low byte without carry
            (0x20D8, FC),       # $2100: A is zero, but Z is clear
            (0x7FD9, FC | FN),  # $8001: high byte sets N
            (0xFFF0, FC | FZ),  # $0018: high byte sets Z
        )
        for initial, expected_flags in cases:
            for carry in (0, FC):
                with self.subTest(initial=f"${initial:04X}", carry=carry):
                    cpu = self.run_block(initial, carry)  # D=0
                    expected = (initial + 40) & 0xFFFF
                    self.assertEqual(cpu.get_le_word(0x10), expected)
                    self.assertEqual((cpu.a, cpu.x, cpu.y), (expected & 0xFF, 0x12, 0x34))
                    self.assertEqual(cpu.flags & (FN | FZ | FC | FV), expected_flags)

    def test_decimal_counterexample(self):
        cpu = self.run_block(0x2009, FD)
        self.assertEqual(cpu.get_le_word(0x10), 0x2037)  # BCD $09 + $28, not $31


if __name__ == "__main__":
    unittest.main()
