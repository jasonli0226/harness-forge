import pytest

from pagealloc import OutOfMemory, PagePool, free_runs


def test_whole_pool_in_one_block():
    pool = PagePool(5)
    assert pool.allocate(5) == 0
    assert pool.free_pages() == 0


def test_largest_free_on_fresh_pool():
    assert PagePool(7).largest_free() == 7


def test_free_runs_counts_trailing_pages():
    assert free_runs([True, False, False]) == [(1, 2)]
    assert free_runs([False, False, False]) == [(0, 3)]
    assert free_runs([True, False, True, False]) == [(1, 1), (3, 1)]


def test_middle_gap_is_not_overfilled():
    pool = PagePool(6)
    assert [pool.allocate(2) for _ in range(3)] == [0, 2, 4]
    pool.free(2)
    with pytest.raises(OutOfMemory):
        pool.allocate(3)
    assert pool.allocate(2) == 2


def test_fragmentation_after_free():
    pool = PagePool(8)
    first = pool.allocate(2)
    pool.allocate(2)
    pool.free(first)
    assert pool.largest_free() == 4
    assert pool.fragmentation() == pytest.approx(1 / 3)


def test_freed_tail_block_is_reused():
    pool = PagePool(6)
    pool.allocate(4)
    tail = pool.allocate(2)
    assert tail == 4
    pool.free(tail)
    assert pool.allocate(2) == 4
