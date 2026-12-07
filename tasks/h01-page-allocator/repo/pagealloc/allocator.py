"""First-fit allocation of contiguous page blocks."""

from pagealloc.runs import free_runs, used_count


class OutOfMemory(Exception):
    """Raised when no free run is large enough for a request."""


class PagePool:
    """A pool of `size` pages handed out in contiguous blocks, first fit."""

    def __init__(self, size):
        if size <= 0:
            raise ValueError("pool size must be positive")
        self._bitmap = [False] * size
        self._blocks = {}  # start page -> block length

    @property
    def size(self):
        return len(self._bitmap)

    def allocate(self, count):
        """Reserve `count` contiguous pages and return the first page index.

        The lowest-addressed free run that can hold the block is used.
        Raises OutOfMemory if no free run is large enough, and ValueError if
        count is smaller than 1.
        """
        if count < 1:
            raise ValueError("count must be at least 1")
        for start, length in free_runs(self._bitmap):
            if length >= count:
                self._mark(start, count, True)
                self._blocks[start] = count
                return start
        raise OutOfMemory(f"no free run of {count} pages")

    def free(self, start):
        """Release the block that begins at page `start`."""
        try:
            count = self._blocks.pop(start)
        except KeyError:
            raise ValueError(f"no block starts at page {start}") from None
        self._mark(start, count, False)

    def free_pages(self):
        """Return the number of free pages."""
        return self.size - used_count(self._bitmap)

    def largest_free(self):
        """Return the length of the largest free run (0 when the pool is full)."""
        return max((length for _, length in free_runs(self._bitmap)), default=0)

    def fragmentation(self):
        """Return 1 - largest_free / free_pages, or 0.0 when nothing is free."""
        free = self.free_pages()
        if free == 0:
            return 0.0
        return 1 - self.largest_free() / free

    def _mark(self, start, count, used):
        for index in range(start, start + count):
            self._bitmap[index] = used
