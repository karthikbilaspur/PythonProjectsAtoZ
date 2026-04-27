"""
198_property_based_test.py - Property-based tests with Hypothesis

Tests complex invariants on SortedDict: sorted order, merge commutativity,
slice consistency. Hypothesis generates thousands of cases automatically.
Run: pip install hypothesis pytest
     pytest 198_property_based_test.py -v
     pytest 198_property_based_test.py --hypothesis-show-statistics
"""
from hypothesis import given, strategies as st, assume, settings, example
import pytest

# --- 1. System under test: SortedDict with invariants ---
class SortedDict:
    """Dict that keeps keys sorted. Supports merge and slice."""
    def __init__(self, items=None):
        self._data = dict(sorted((items or {}).items()))

    def __setitem__(self, k, v):
        self._data[k] = v
        # re-sort: invariant is keys always sorted
        self._data = dict(sorted(self._data.items()))

    def __getitem__(self, k):
        return self._data[k]

    def keys(self):
        return list(self._data.keys())

    def items(self):
        return list(self._data.items())

    def merge(self, other: 'SortedDict') -> 'SortedDict':
        """Merge: other overwrites self on conflict."""
        merged = self._data.copy()
        merged.update(other._data)
        return SortedDict(merged)

    def slice(self, start=None, end=None) -> 'SortedDict':
        """Return SortedDict with keys in [start, end)."""
        items = {k: v for k, v in self._data.items() if (start is None or k >= start)
                 and (end is None or k < end)}
        return SortedDict(items)

    def __repr__(self):
        return f"SortedDict({self._data})"

    def __eq__(self, other):
        return isinstance(other, SortedDict) and self._data == other._data

# --- 2. Hypothesis strategies: generate test data ---
# Strategy for keys: small ints to increase collision chance
keys = st.integers(min_value=-10, max_value=10)
vals = st.integers()
dict_items = st.dictionaries(keys, vals, max_size=20)

@st.composite
def sorted_dicts(draw):
    """Custom strategy: build SortedDict from random dict."""
    return SortedDict(draw(dict_items))

# --- 3. Properties / Invariants ---
@given(sd=sorted_dicts())
def test_keys_always_sorted(sd: SortedDict):
    """Invariant 1: keys() is always in ascending order."""
    ks = sd.keys()
    assert ks == sorted(ks), f"Keys not sorted: {ks}"

@given(d=dict_items)
@example(d={1: 0, 0: 1}) # ensure edge case tested
def test_init_preserves_data(d):
    """Invariant 2: init keeps all items, just sorts them."""
    sd = SortedDict(d)
    assert dict(sd.items()) == d
    assert sd.keys() == sorted(d.keys())

@given(a=sorted_dicts(), b=sorted_dicts())
def test_merge_associative(a, b):
    """Invariant 3: (a.merge(b)).keys == sorted(set(a.keys) | set(b.keys))"""
    merged = a.merge(b)
    expected_keys = sorted(set(a.keys()) | set(b.keys()))
    assert merged.keys() == expected_keys

@given(a=sorted_dicts(), k=keys, v=vals)
def test_setitem_maintains_sort(a, k, v):
    """Invariant 4: __setitem__ never breaks sort."""
    a[k] = v
    ks = a.keys()
    assert ks == sorted(ks)
    assert a[k] == v

@given(sd=sorted_dicts(), data=st.data())
def test_slice_subset(sd, data):
    """Invariant 5: slice returns subset with correct bounds."""
    ks = sd.keys()
    if not ks: return # empty case
    # draw valid start/end from existing keys
    start = data.draw(st.sampled_from([None] + ks))
    end = data.draw(st.sampled_from([None] + ks + [max(ks) + 1]))
    assume(start is None or end is None or start <= end)

    sl = sd.slice(start, end)
    for k in sl.keys():
        assert (start is None or k >= start) and (end is None or k < end)
    # Check no keys lost
    expected = {k: sd[k] for k in ks if (start is None or k >= start)
                and (end is None or k < end)}
    assert dict(sl.items()) == expected

# --- 4. Metamorphic property: merge then slice == slice then merge ---
@given(a=sorted_dicts(), b=sorted_dicts(), start=st.one_of(st.none(), keys),
       end=st.one_of(st.none(), keys))
@settings(max_examples=500) # more cases for complex prop
def test_merge_slice_commute(a, b, start, end):
    """Invariant 6: merge then slice == slice each then merge."""
    assume(start is None or end is None or start <= end)
    left = a.merge(b).slice(start, end)
    right = a.slice(start, end).merge(b.slice(start, end))
    assert left == right, f"Merge/slice not commutative: {left}!= {right}"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])