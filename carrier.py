"""Finite synchronization checks for a fixed Thue–Morse difference source."""
from itertools import product

from pilot import square_free


def carrier_factors(size, phases=1):
    if phases == -1:
        return tuple(sorted({
            tuple(a + (0 if b == (a + 1) % 3 else 3) for a, b in zip(word, word[1:]))
            for word in carrier_factors(size + 1)
        }))
    # Every length-(size+1) factor meets at most two substitution blocks.
    pairs = list(product((0, 1), repeat=2))
    for _ in range(max((size - 1).bit_length(), phases.bit_length() - 1)):
        pairs = [tuple(x for bit in pair for x in (bit, 1 - bit)) for pair in pairs]
    factors = set()
    for pair in pairs:
        differences = tuple(b - a + 1 for a, b in zip(pair, pair[1:]))
        for i in range(len(differences) - size + 1):
            factors.add(tuple(3 * ((i + j) % phases) + letter
                              for j, letter in enumerate(differences[i:i + size])))
    return tuple(sorted(factors))


def check_factor_control():
    # Independent production of the source by counting binary digits.
    binary = [index.bit_count() % 2 for index in range(1024)]
    source = [b - a + 1 for a, b in zip(binary, binary[1:])]
    for phases in (1, 2, 4, 8, -1):
        if phases == -1:
            typed = [a + (0 if b == (a + 1) % 3 else 3)
                     for a, b in zip(source, source[1:])]
        else:
            typed = [3 * (i % phases) + letter for i, letter in enumerate(source)]
        for size in (2, 5):
            direct = {tuple(typed[i:i + size]) for i in range(len(typed) - size + 1)}
            if direct != set(carrier_factors(size, phases)):
                raise AssertionError("Carrier factor enumeration failed independent control")


def synchronized(images, strides, phases=1):
    for stride in strides:
        blocks = [image[::stride] for image in images]
        length = len(blocks[0])
        if not any(len(set(column[:3])) == 3 and
                   all(value == column[index % 3] for index, value in enumerate(column))
                   for column in zip(*blocks)):
            return False
        for a, b in carrier_factors(2, phases):
            joined = blocks[a] + blocks[b]
            if any(joined[shift:shift + length] in blocks for shift in range(1, length)):
                return False
        for word in carrier_factors(5, phases):
            if not square_free("".join(blocks[letter] for letter in word)):
                return False
    return True


class PhaseCarrier:
    """Track the starting output residue across equally long short blocks."""
    def __init__(self, length, phases, strides):
        self.length = length
        self.phases = phases
        self.strides = strides
        self.words = self.factors(5)
        self.blocks = self.factors(1)
        self.neighbors = self.factors(2)
        binary = [i.bit_count() % 2 for i in range(512)]
        source = [b - a + 1 for a, b in zip(binary, binary[1:])]
        direct = {tuple(3 * j % (3 * phases) + value
                        for j, value in enumerate(source[i:i + 5 * phases]))
                  for i in range(0, len(source) - 5 * phases + 1, phases)}
        if direct != set(self.words):
            raise AssertionError("Macro-block factor control failed")

    def factors(self, count):
        return tuple(word for word in carrier_factors(count * self.phases, self.phases)
                     if word[0] < 3)

    def markers(self, stride):
        for phase in range(self.phases):
            yield tuple(
                tuple((3 * phase + letter) * self.length + slot for letter in range(3))
                for slot in range((-phase * self.length) % stride, self.length, stride)
            )

    def marker_count(self):
        return sum(len(slots) for stride in self.strides for slots in self.markers(stride))

    def synchronize_violations(self, images, stride):
        from itertools import chain

        def indices(word):
            return tuple(chain.from_iterable(
                range(i * self.length, (i + 1) * self.length) for i in word
            ))[::stride]

        def output(word):
            return "".join(images[i] for i in word)[::stride]

        block_images = {}
        for word in self.blocks:
            block_images.setdefault(output(word), []).append(indices(word))
        length = self.length * self.phases // stride
        for word in self.neighbors:
            joined = output(word)
            positions = indices(word)
            for offset in range(1, length):
                factor = joined[offset:offset + length]
                for aligned in block_images.get(factor, ()):
                    yield zip(aligned, positions[offset:offset + length])

    def check(self, images):
        for stride in self.strides:
            for slots in self.markers(stride):
                if not any(len({images[index // self.length][index % self.length]
                                for index in indices}) == 3 for indices in slots):
                    return False
            if next(self.synchronize_violations(images, stride), None) is not None:
                return False
            if not all(square_free("".join(images[i] for i in word)[::stride])
                       for word in self.words):
                return False
        return True
