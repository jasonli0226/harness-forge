"""A tiny first-fit page allocator over a fixed pool of pages."""

from pagealloc.allocator import OutOfMemory, PagePool
from pagealloc.runs import free_runs, used_count

__all__ = ["OutOfMemory", "PagePool", "free_runs", "used_count"]
