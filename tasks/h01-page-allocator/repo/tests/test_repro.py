from pagealloc import PagePool


def test_last_page_can_be_allocated():
    pool = PagePool(4)
    assert pool.allocate(3) == 0
    assert pool.allocate(1) == 3
